use anyhow::Context;
use std::time::Duration;
use tokio::net::TcpListener;
use tokio::signal::unix::{SignalKind, signal};
use tokio::time::timeout;
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;
use watchman::watch::Settings;
use watchman::{config, page, watch};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [file, address] = args.as_slice() else {
        anyhow::bail!("usage: watchman CONFIG LISTEN_ADDRESS");
    };
    let text = std::fs::read_to_string(file).with_context(|| file.clone())?;
    let targets = config::parse(&text).map_err(|m| anyhow::anyhow!(m.join("\n")))?;
    let listener = TcpListener::bind(address)
        .await
        .with_context(|| address.clone())?;
    println!(
        "watching {} addresses, page on http://{}",
        targets.len(),
        listener.local_addr()?
    );

    let settings = Settings {
        limit: Duration::from_secs(2),
        at_once: 50,
    };
    let (stop, tasks) = (CancellationToken::new(), TaskTracker::new());
    let (mut news, overview) = watch::start(targets, &settings, &stop, &tasks);
    tasks.spawn(page::serve(listener, overview, stop.clone(), tasks.clone()));

    let mut term = signal(SignalKind::terminate())?;
    loop {
        tokio::select! {
            event = news.recv() => match event {
                Some(event) => println!("{} is {:?}: {}", event.name, event.health, event.reason),
                None => break,
            },
            _ = term.recv() => break,
            _ = tokio::signal::ctrl_c() => break,
        }
    }
    println!("stopping");
    stop.cancel();
    tasks.close();
    while let Some(event) = news.recv().await {
        println!("{} is {:?}: {}", event.name, event.health, event.reason);
    }
    match timeout(Duration::from_secs(10), tasks.wait()).await {
        Ok(()) => println!("good night"),
        Err(_) => println!("{} tasks did not finish in time", tasks.len()),
    }
    Ok(())
}
