//! A small service with lamps in it.

use axum::extract::{MatchedPath, Path, Request, State};
use axum::http::StatusCode;
use axum::middleware::{Next, from_fn_with_state};
use axum::response::Response;
use axum::{Router, routing::get};
use prometheus_client::encoding::{EncodeLabelSet, text::encode};
use prometheus_client::metrics::{counter::Counter, family::Family, histogram::Histogram};
use prometheus_client::registry::Registry;
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::time::{Duration, Instant};
use tracing::{Instrument, info, info_span, warn};

#[derive(Clone, Debug, Hash, PartialEq, Eq, EncodeLabelSet)]
struct Labels {
    route: String,
    status: u16,
}

/// All numbers of the service. Cheap to clone.
#[derive(Clone)]
pub struct Metrics {
    requests: Family<Labels, Counter>,
    seconds: Histogram,
    registry: Arc<Registry>,
    last_id: Arc<AtomicU64>,
}

impl Metrics {
    #[expect(clippy::new_without_default, reason = "new says more here")]
    pub fn new() -> Self {
        let requests = Family::default();
        let seconds = Histogram::new([0.01, 0.05, 0.1, 0.3, 1.0]);
        let mut registry = Registry::default();
        registry.register(
            "http_requests",
            "Requests by route and status",
            requests.clone(),
        );
        registry.register(
            "http_request_seconds",
            "Duration of a request",
            seconds.clone(),
        );
        Metrics {
            requests,
            seconds,
            registry: Arc::new(registry),
            last_id: Arc::default(),
        }
    }
}

/// Around every request: a span with its number, one line at the end, the metrics.
async fn lamps(State(metrics): State<Metrics>, request: Request, next: Next) -> Response {
    let start = Instant::now();
    let route = match request.extensions().get::<MatchedPath>() {
        Some(pattern) => pattern.as_str().to_string(),
        None => "unknown".to_string(),
    };
    let request_id = metrics.last_id.fetch_add(1, Relaxed) + 1;
    let span = info_span!("request", request_id, method = %request.method(), route);
    let response = next.run(request).instrument(span.clone()).await;

    let status = response.status().as_u16();
    let seconds = start.elapsed().as_secs_f64();
    span.in_scope(|| info!(status, ms = seconds * 1000.0, "finished"));
    let labels = Labels { route, status };
    metrics.requests.get_or_create(&labels).inc();
    metrics.seconds.observe(seconds);
    response
}

async fn show_metrics(State(metrics): State<Metrics>) -> Result<String, StatusCode> {
    let mut text = String::new();
    encode(&mut text, &metrics.registry).map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(text)
}

// ---- The service itself. Nothing to do here. ----

async fn order(Path(id): Path<u32>) -> Result<String, StatusCode> {
    look_up(id).await.ok_or(StatusCode::NOT_FOUND)
}

/// Knows nothing about requests, and yet its messages carry the number.
async fn look_up(id: u32) -> Option<String> {
    tokio::time::sleep(Duration::from_millis(u64::from(id % 7))).await;
    if id > 1000 {
        warn!(order = id, "somebody asks for an order that does not exist");
        return None;
    }
    info!(order = id, "found");
    Some(format!("order {id}"))
}

pub fn app(metrics: Metrics) -> Router {
    Router::new()
        .route("/orders/{id}", get(order))
        .route_layer(from_fn_with_state(metrics.clone(), lamps))
        .route("/metrics", get(show_metrics))
        .with_state(metrics)
}
