use anyhow::Context;
use std::path::PathBuf;
use tokio::net::TcpListener;
use tokio::signal::unix::{SignalKind, signal};
use tokio_util::sync::CancellationToken;

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let mut arguments = std::env::args().skip(1);
    let address = arguments.next().context("usage: pantry ADDRESS FILE")?;
    let path = PathBuf::from(arguments.next().context("usage: pantry ADDRESS FILE")?);
    let listener = TcpListener::bind(&address)
        .await
        .with_context(|| format!("{address} is not free"))?;
    let stop = CancellationToken::new();
    let mut end = signal(SignalKind::terminate())?;
    let ending = stop.clone();
    tokio::spawn(async move {
        tokio::select! { _ = end.recv() => {}, _ = tokio::signal::ctrl_c() => {} }
        ending.cancel();
    });
    println!("open at {address}");
    pantry::serve(listener, &path, stop).await?;
    println!("closed");
    Ok(())
}
