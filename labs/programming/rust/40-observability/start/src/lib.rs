//! A small service with lamps in it.

use axum::extract::{Path, Request, State};
use axum::http::StatusCode;
use axum::middleware::{Next, from_fn_with_state};
use axum::response::Response;
use axum::{Router, routing::get};
use std::time::Duration;
use tracing::{info, warn};

/// All numbers of the service. Cheap to clone.
#[derive(Clone)]
pub struct Metrics {
    // TODO part 1
}

impl Metrics {
    #[expect(clippy::new_without_default, reason = "new says more here")]
    pub fn new() -> Self {
        Metrics {}
    }
}

/// Around every request: a span with its number, one line at the end, the metrics.
async fn lamps(State(_metrics): State<Metrics>, request: Request, next: Next) -> Response {
    // TODO part 2
    next.run(request).await
}

async fn show_metrics(State(_metrics): State<Metrics>) -> Result<String, StatusCode> {
    // TODO part 1
    Err(StatusCode::NOT_IMPLEMENTED)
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
