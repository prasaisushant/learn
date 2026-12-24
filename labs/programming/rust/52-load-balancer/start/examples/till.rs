//! A small backend. Usage: till PORT DELAY_MS
use axum::{Router, routing::get};
use std::time::Duration;

#[tokio::main]
async fn main() {
    let arguments: Vec<u64> = std::env::args()
        .skip(1)
        .map(|a| a.parse().expect("a number"))
        .collect();
    let (port, delay) = (arguments[0], Duration::from_millis(arguments[1]));
    let order = move || async move {
        tokio::time::sleep(delay).await;
        format!("till {port}\n")
    };
    let app = Router::new()
        .route("/order", get(order).post(order))
        .route("/health", get(|| async { "fine" }));
    let listener = tokio::net::TcpListener::bind(("127.0.0.1", port as u16))
        .await
        .unwrap();
    axum::serve(listener, app).await.unwrap();
}
