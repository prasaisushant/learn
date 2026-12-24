//! A tiny web server with the status page.

use crate::state::Health;
use crate::watch::Overview;
use std::io;
use std::sync::Arc;
use std::time::Duration;
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::{Semaphore, watch};
use tokio::time::{sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;

/// So many guests at most. Everybody else waits at the door.
const GUESTS: usize = 100;
/// A guest who says nothing must go after this time.
const PATIENCE: Duration = Duration::from_secs(5);

pub async fn serve(
    listener: TcpListener,
    overview: watch::Receiver<Overview>,
    stop: CancellationToken,
    tasks: TaskTracker,
) {
    let seats = Arc::new(Semaphore::new(GUESTS));
    loop {
        let seat = Arc::clone(&seats).acquire_owned().await;
        let accepted = tokio::select! {
            () = stop.cancelled() => return,
            accepted = listener.accept() => accepted,
        };
        match accepted {
            Ok((stream, _)) => {
                let text = render(&overview.borrow());
                tasks.spawn(async move {
                    let _ = timeout(PATIENCE, answer(stream, text)).await;
                    drop(seat);
                });
            }
            // For example: too many open files. Take a breath instead of trying in circles.
            Err(problem) => {
                eprintln!("accept: {problem}");
                sleep(Duration::from_millis(100)).await;
            }
        }
    }
}

async fn answer(mut stream: TcpStream, text: String) -> io::Result<()> {
    let (reader, mut writer) = stream.split();
    let mut lines = BufReader::new(reader.take(8 * 1024)).lines();
    // Read the request up to the empty line. We answer the same to everybody.
    while lines.next_line().await?.is_some_and(|l| !l.is_empty()) {}
    let head = format!(
        "HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
        text.len()
    );
    writer.write_all(head.as_bytes()).await?;
    writer.write_all(text.as_bytes()).await?;
    writer.shutdown().await
}

fn render(overview: &Overview) -> String {
    let down = overview
        .values()
        .filter(|e| e.health == Health::Down)
        .count();
    let mut text = format!("{} addresses, {down} down\n", overview.len());
    for (name, entry) in overview {
        let health = format!("{:?}", entry.health);
        text += &format!("{health:<8} {name:<12} {}\n", entry.last);
    }
    text
}
