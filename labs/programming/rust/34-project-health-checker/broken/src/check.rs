//! Tries one address once.

use crate::config::{Kind, Target};
use std::time::Duration;
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};
use tokio::net::TcpStream;
use tokio::time::{Instant, timeout};

/// Gives the time that it took, or a short text with the reason.
pub async fn check(target: &Target, limit: Duration) -> Result<Duration, String> {
    let start = Instant::now();
    talk(target, limit).await?;
    Ok(start.elapsed())
}

async fn talk(target: &Target, limit: Duration) -> Result<(), String> {
    let connected = timeout(limit, TcpStream::connect(&target.address)).await;
    let connected = connected.map_err(|_| format!("no answer within {limit:?}"))?;
    let mut stream = connected.map_err(|e| format!("connect: {e}"))?;
    let Kind::Http { path } = &target.kind else {
        return Ok(());
    };
    let host = &target.address;
    let request = format!("GET {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n");
    let sent = stream.write_all(request.as_bytes()).await;
    sent.map_err(|e| format!("send: {e}"))?;

    // Only the first line matters, and it is never longer than this.
    let mut first = String::new();
    let mut reader = BufReader::new(stream.take(1024));
    let read = reader.read_line(&mut first).await;
    read.map_err(|e| format!("read: {e}"))?;
    let status = first.split(' ').nth(1).and_then(|s| s.parse::<u16>().ok());
    match status {
        Some(200..=399) => Ok(()),
        Some(status) => Err(format!("status {status}")),
        None => Err("this is no HTTP".into()),
    }
}
