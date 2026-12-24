use pantry::{resp, serve};
use std::net::SocketAddr;
use std::path::Path;
use std::time::{Duration, Instant};
use tempfile::tempdir;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::task::{JoinHandle, JoinSet};
use tokio::time::{sleep, timeout};
use tokio_util::sync::CancellationToken;

struct Server {
    address: SocketAddr,
    stop: CancellationToken,
    work: JoinHandle<anyhow::Result<()>>,
}

impl Server {
    async fn start(path: &Path) -> Self {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let (address, stop, path) = (
            listener.local_addr().unwrap(),
            CancellationToken::new(),
            path.to_owned(),
        );
        let end = stop.clone();
        let work = tokio::spawn(async move { serve(listener, &path, end).await });
        Server {
            address,
            stop,
            work,
        }
    }

    /// Sends these bytes and reads until so many bytes have come back.
    async fn ask(&self, bytes: &[u8], answer: usize) -> String {
        let mut stream = TcpStream::connect(self.address).await.unwrap();
        stream.write_all(bytes).await.unwrap();
        let mut out = vec![0; answer];
        timeout(Duration::from_secs(5), stream.read_exact(&mut out))
            .await
            .expect("no answer")
            .unwrap();
        String::from_utf8(out).unwrap()
    }

    async fn stop(self) {
        self.stop.cancel();
        timeout(Duration::from_secs(5), self.work)
            .await
            .expect("does not end")
            .unwrap()
            .unwrap();
    }
}

fn requests(lines: &[&str]) -> Vec<u8> {
    let mut out = vec![];
    for line in lines {
        let texts: Vec<&[u8]> = line.split(' ').map(str::as_bytes).collect();
        resp::write_request(&mut out, &texts);
    }
    out
}

#[tokio::test]
async fn answers_come_in_the_order_of_the_questions() {
    let folder = tempdir().unwrap();
    let server = Server::start(&folder.path().join("log")).await;
    let want = "+OK\r\n$3\r\n280\r\n:281\r\n$-1\r\n:1\r\n:0\r\n-ERR unknown command\r\n+PONG\r\n";
    let lines = [
        "SET tea 280",
        "GET tea",
        "incr tea",
        "GET milk",
        "DEL tea milk",
        "DBSIZE",
        "DANCE",
        "PING",
    ];
    assert_eq!(server.ask(&requests(&lines), want.len()).await, want);
    server.stop().await;
}

#[tokio::test]
async fn a_request_may_come_in_crumbs() {
    let folder = tempdir().unwrap();
    let server = Server::start(&folder.path().join("log")).await;
    let mut stream = TcpStream::connect(server.address).await.unwrap();
    for byte in requests(&["SET tea 280"]) {
        stream.write_all(&[byte]).await.unwrap();
        tokio::task::yield_now().await;
    }
    let mut out = [0; 5];
    timeout(Duration::from_secs(5), stream.read_exact(&mut out))
        .await
        .unwrap()
        .unwrap();
    assert_eq!(&out, b"+OK\r\n");
}

/// The end of a piece is seldom the end of a request.
#[tokio::test]
async fn one_and_a_half_requests() {
    let folder = tempdir().unwrap();
    let server = Server::start(&folder.path().join("log")).await;
    let mut stream = TcpStream::connect(server.address).await.unwrap();
    let bytes = requests(&["SET tea 280", "GET tea"]);
    let (first, second) = bytes.split_at(bytes.len() - 6);
    let mut out = [0; 14];
    stream.write_all(first).await.unwrap();
    stream.read_exact(&mut out[..5]).await.unwrap();
    stream.write_all(second).await.unwrap();
    timeout(Duration::from_secs(5), stream.read_exact(&mut out[5..]))
        .await
        .expect("no answer")
        .unwrap();
    assert_eq!(&out, b"+OK\r\n$3\r\n280\r\n");
}

#[tokio::test(flavor = "multi_thread")]
async fn no_order_gets_lost_and_everything_survives() {
    let folder = tempdir().unwrap();
    let path = folder.path().join("log");
    let server = Server::start(&path).await;
    let mut guests = JoinSet::new();
    for _ in 0..20 {
        let address = server.address;
        guests.spawn(async move {
            let mut stream = TcpStream::connect(address).await.unwrap();
            stream
                .write_all(&requests(&["INCR orders"]).repeat(100))
                .await
                .unwrap();
            stream.shutdown().await.unwrap();
            let mut out = String::new();
            stream.read_to_string(&mut out).await.unwrap();
            assert_eq!(out.lines().count(), 100);
        });
    }
    guests.join_all().await;
    server.stop().await;

    // The power has failed while writing: half an entry at the end.
    let mut log = std::fs::read(&path).unwrap();
    log.extend(b"*3\r\n$3\r\nSET\r\n$6\r\nord");
    std::fs::write(&path, log).unwrap();
    let server = Server::start(&path).await;
    assert_eq!(
        server.ask(&requests(&["GET orders"]), 10).await,
        "$4\r\n2000\r\n"
    );
    server.stop().await;
    assert!(
        std::fs::metadata(&path).unwrap().len() < 100,
        "the log has not been tidied up"
    );
}

#[tokio::test]
async fn nonsense_gets_an_answer_and_the_door() {
    let folder = tempdir().unwrap();
    let server = Server::start(&folder.path().join("log")).await;
    let mut stream = TcpStream::connect(server.address).await.unwrap();
    let mut bytes = requests(&["PING"]);
    bytes.extend(b"*1\r\n$999999999\r\n");
    stream.write_all(&bytes).await.unwrap();
    let mut out = String::new();
    timeout(Duration::from_secs(5), stream.read_to_string(&mut out))
        .await
        .unwrap()
        .unwrap();
    assert_eq!(out, "+PONG\r\n-ERR Protocol error: request too long\r\n");
}

/// One guest asks for gigabytes and reads nothing. The others must not notice it, nor the memory.
#[tokio::test(flavor = "multi_thread")]
async fn a_lazy_reader_does_not_stop_the_others() {
    let folder = tempdir().unwrap();
    let server = Server::start(&folder.path().join("log")).await;
    let large = "x".repeat(500_000);
    server
        .ask(&requests(&[&format!("SET film {large}")]), 5)
        .await;
    let mut lazy = TcpStream::connect(server.address).await.unwrap();
    let many = requests(&["GET film"]).repeat(100_000);
    let asking = tokio::spawn(async move { lazy.write_all(&many).await.map(|()| lazy) });
    sleep(Duration::from_millis(300)).await;
    let start = Instant::now();
    server.ask(&requests(&["PING"]), 7).await;
    assert!(
        start.elapsed() < Duration::from_millis(500),
        "{:?}",
        start.elapsed()
    );
    let status = std::fs::read_to_string("/proc/self/status").unwrap();
    let memory = status.lines().find_map(|line| {
        line.strip_prefix("VmRSS:")?
            .trim()
            .strip_suffix(" kB")?
            .parse()
            .ok()
    });
    assert!(
        memory.unwrap_or(0) < 200_000,
        "{memory:?} KB of memory for one guest"
    );
    asking.abort();
}

#[tokio::test]
async fn stopping_does_not_wait_for_sleepers() {
    let folder = tempdir().unwrap();
    let server = Server::start(&folder.path().join("log")).await;
    let _idle = TcpStream::connect(server.address).await.unwrap();
    sleep(Duration::from_millis(50)).await;
    server.stop().await;
}
