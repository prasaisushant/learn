pub mod keeper;
pub mod resp;

use anyhow::Context;
use bytes::BytesMut;
use keeper::{Job, Keeper};
use std::path::Path;
use std::sync::Arc;
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::{Semaphore, mpsc, oneshot};
use tokio::time::timeout;
use tokio_util::sync::CancellationToken;

const MOST_GUESTS: usize = 1000;
/// So many jobs may wait for the keeper. Then the guests have to wait.
const WAITING: usize = 100;
/// So many requests of one guest are done together.
const PIPELINE: usize = 1000;
/// Whoever does not take their answers for this long is thrown out.
const PATIENCE: Duration = Duration::from_secs(10);

/// Runs until `stop`. Then everybody gets the answers to what they have already asked.
pub async fn serve(
    listener: TcpListener,
    path: &Path,
    stop: CancellationToken,
) -> anyhow::Result<()> {
    let keeper = Keeper::open(path)?;
    let (jobs, waiting) = mpsc::channel(WAITING);
    let end = stop.clone();
    let keeper = std::thread::spawn(move || {
        // If the keeper gives up, nobody can be served any more.
        let _end = end.drop_guard();
        keeper.run(waiting)
    });

    let places = Arc::new(Semaphore::new(MOST_GUESTS));
    loop {
        let (place, accepted) = tokio::select! {
            both = async { (places.clone().acquire_owned().await, listener.accept().await) } => both,
            _ = stop.cancelled() => break,
        };
        let (stream, guest) = match accepted {
            Ok(accepted) => accepted,
            Err(error) => {
                eprintln!("nobody can come in: {error}");
                tokio::time::sleep(Duration::from_millis(100)).await;
                continue;
            }
        };
        let (jobs, stop) = (jobs.clone(), stop.clone());
        tokio::spawn(async move {
            if let Err(error) = talk(stream, jobs, stop).await {
                eprintln!("{guest}: {error:#}");
            }
            drop(place);
        });
    }
    // When the last guest has gone, the last sender is gone. Then the keeper ends.
    drop(jobs);
    tokio::task::spawn_blocking(|| keeper.join())
        .await?
        .ok()
        .context("the keeper has panicked")?
}

async fn talk(
    mut stream: TcpStream,
    jobs: mpsc::Sender<Job>,
    stop: CancellationToken,
) -> anyhow::Result<()> {
    stream.set_nodelay(true)?;
    let mut buffer = BytesMut::with_capacity(16 * 1024);
    loop {
        // Everything that has already arrived completely.
        let mut requests = vec![];
        let mut nonsense = None;
        while requests.len() < PIPELINE && nonsense.is_none() {
            match resp::take(&mut buffer) {
                Ok(Some(request)) => requests.push(request),
                Ok(None) => break,
                Err(error) => nonsense = Some(error),
            }
        }
        let quiet = requests.is_empty();
        while !requests.is_empty() {
            let (answer, answered) = oneshot::channel();
            jobs.send(Job { requests, answer })
                .await
                .ok()
                .context("the keeper is gone")?;
            let answer = answered.await.context("the keeper is gone")?;
            timeout(PATIENCE, stream.write_all(&answer.bytes))
                .await
                .context("does not take the answers")??;
            requests = answer.rest;
        }
        if !quiet {
            buffer.clear(); // everything is done
        }
        if quiet && nonsense.is_none() {
            let read = tokio::select! {
                read = stream.read_buf(&mut buffer) => read?,
                _ = stop.cancelled() => return Ok(()),
            };
            if read == 0 {
                return Ok(());
            }
        }
        if let Some(error) = nonsense {
            let mut out = vec![];
            resp::write_error(&mut out, &format!("Protocol error: {}", error.0));
            timeout(PATIENCE, stream.write_all(&out))
                .await
                .context("does not take the answers")??;
            return Ok(());
        }
    }
}
