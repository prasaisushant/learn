use lamps::{Metrics, app};
use tracing_subscriber::EnvFilter;

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let filter = EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info"));
    tracing_subscriber::fmt()
        .json()
        .with_env_filter(filter)
        .init();
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    tracing::info!(address = %listener.local_addr()?, "started");
    axum::serve(listener, app(Metrics::new())).await
}
