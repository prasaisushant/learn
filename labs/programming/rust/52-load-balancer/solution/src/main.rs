use anyhow::Context;
use doorman::{Doorman, config::Config};
use std::path::PathBuf;
use std::time::Duration;
use tokio::signal::unix::{SignalKind, signal};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt()
        .without_time()
        .with_target(false)
        .init();
    let path = PathBuf::from(
        std::env::args()
            .nth(1)
            .context("usage: doorman CONFIG.toml")?,
    );
    let mut reload = signal(SignalKind::hangup())?;
    let mut end = signal(SignalKind::terminate())?;

    let door = Doorman::start(Config::read(&path)?).await?;
    tracing::info!("open at {}", door.address);
    loop {
        tokio::select! {
            _ = reload.recv() => match Config::read(&path).and_then(|config| door.reload(config)) {
                Ok(()) => tracing::info!("new settings"),
                Err(error) => tracing::error!("keeping the old settings: {error:#}"),
            },
            _ = end.recv() => break,
            _ = tokio::signal::ctrl_c() => break,
        }
    }
    tracing::info!("closing, waiting for the guests");
    door.stop(Duration::from_secs(20)).await
}
