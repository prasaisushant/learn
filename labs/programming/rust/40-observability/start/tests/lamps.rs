use axum::Router;
use axum::body::Body;
use axum::http::Request;
use futures::future::join_all;
use http_body_util::BodyExt;
use lamps::{Metrics, app};
use serde_json::Value;
use std::io::Write;
use std::sync::{Arc, Mutex};
use tower::ServiceExt;

/// Catches the log in memory.
#[derive(Clone, Default)]
struct Paper(Arc<Mutex<Vec<u8>>>);

impl Write for Paper {
    fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
        self.0.lock().unwrap().extend_from_slice(bytes);
        Ok(bytes.len())
    }
    fn flush(&mut self) -> std::io::Result<()> {
        Ok(())
    }
}

impl Paper {
    /// From here on, all messages of this thread land on this paper.
    fn new() -> (Self, tracing::subscriber::DefaultGuard) {
        let paper = Paper::default();
        let writer = paper.clone();
        let subscriber = tracing_subscriber::fmt()
            .json()
            .with_max_level(tracing::Level::INFO)
            .with_writer(move || writer.clone())
            .finish();
        (paper, tracing::subscriber::set_default(subscriber))
    }
    fn text(&self) -> String {
        String::from_utf8(self.0.lock().unwrap().clone()).unwrap()
    }
    fn lines(&self) -> Vec<Value> {
        let text = self.text();
        text.lines()
            .map(|line| serde_json::from_str(line).unwrap())
            .collect()
    }
}

async fn ask(app: &Router, path: &str) -> (u16, String) {
    let request = Request::get(path)
        .header("authorization", "Bearer very-secret-token")
        .body(Body::empty())
        .unwrap();
    let response = app.clone().oneshot(request).await.unwrap();
    let status = response.status().as_u16();
    let body = response.into_body().collect().await.unwrap().to_bytes();
    (status, String::from_utf8(body.to_vec()).unwrap())
}

#[tokio::test]
async fn one_line_at_the_end_of_each_request() {
    let (paper, _guard) = Paper::new();
    let app = app(Metrics::new());
    ask(&app, "/orders/3").await;
    ask(&app, "/orders/5000").await;
    let lines = paper.lines();
    let finished: Vec<&Value> = lines
        .iter()
        .filter(|l| l["fields"]["message"] == "finished")
        .collect();
    assert_eq!(finished.len(), 2);
    assert_eq!(finished[0]["fields"]["status"], 200);
    assert_eq!(finished[1]["fields"]["status"], 404);
    for line in finished {
        assert_eq!(line["span"]["route"], "/orders/{id}");
        assert_eq!(line["span"]["method"], "GET");
        assert!(line["fields"]["ms"].is_number());
    }
}

#[tokio::test]
async fn every_message_has_the_right_number() {
    let (paper, _guard) = Paper::new();
    let app = app(Metrics::new());
    let paths: Vec<String> = (1..=40).map(|id| format!("/orders/{id}")).collect();
    join_all(paths.iter().map(|path| ask(&app, path))).await;

    let mut seen = std::collections::HashMap::<u64, (u32, u32)>::new();
    for line in paper.lines() {
        let id = line["span"]["request_id"]
            .as_u64()
            .expect("each line has a request_id");
        assert_eq!(
            line["spans"].as_array().unwrap().len(),
            1,
            "a foreign span is open: {line}"
        );
        let entry = seen.entry(id).or_default();
        match line["fields"]["message"].as_str().unwrap() {
            "found" => entry.0 += 1,
            "finished" => entry.1 += 1,
            other => panic!("{other}"),
        }
    }
    assert_eq!(seen.len(), 40);
    assert!(seen.values().all(|counts| *counts == (1, 1)), "{seen:?}");
}

#[tokio::test]
async fn the_token_is_never_written() {
    let (paper, _guard) = Paper::new();
    let app = app(Metrics::new());
    ask(&app, "/orders/3").await;
    assert!(!paper.text().is_empty());
    assert!(
        !paper.text().contains("very-secret-token"),
        "{}",
        paper.text()
    );
}

#[tokio::test]
async fn metrics_by_pattern() {
    let app = app(Metrics::new());
    for path in ["/orders/1", "/orders/2", "/orders/3", "/orders/5000"] {
        ask(&app, path).await;
    }
    let (status, text) = ask(&app, "/metrics").await;
    assert_eq!(status, 200);
    for expected in [
        r#"http_requests_total{route="/orders/{id}",status="200"} 3"#,
        r#"http_requests_total{route="/orders/{id}",status="404"} 1"#,
        "http_request_seconds_count 4",
        r#"http_request_seconds_bucket{le="0.3"}"#,
    ] {
        assert!(text.contains(expected), "missing: {expected}\n{text}");
    }
}
