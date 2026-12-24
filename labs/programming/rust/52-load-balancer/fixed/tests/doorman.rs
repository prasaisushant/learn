use axum::Router;
use axum::http::HeaderMap;
use axum::routing::{get, post};
use doorman::{Doorman, config::Config};
use std::net::SocketAddr;
use std::sync::Arc;
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::time::Duration;
use tokio::net::TcpListener;
use tokio::time::{Instant, sleep};

/// A backend that answers with its name and counts the orders.
async fn till(name: &'static str) -> (SocketAddr, Arc<AtomicU32>) {
    let orders = Arc::new(AtomicU32::new(0));
    let count = orders.clone();
    let app = Router::new()
        .route("/", get(move || async move { name }))
        .route(
            "/who",
            get(|headers: HeaderMap| async move {
                headers["x-forwarded-for"].to_str().unwrap().to_owned()
            }),
        )
        .route(
            "/slow",
            get(|| async { sleep(Duration::from_millis(300)).await }),
        )
        .route(
            "/order",
            post(move || async move {
                count.fetch_add(1, Relaxed);
                sleep(Duration::from_secs(5)).await;
            }),
        )
        .route("/health", get(|| async {}));
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let address = listener.local_addr().unwrap();
    tokio::spawn(async { axum::serve(listener, app).await.unwrap() });
    (address, orders)
}

/// An address where nobody is.
async fn nobody() -> SocketAddr {
    TcpListener::bind("127.0.0.1:0")
        .await
        .unwrap()
        .local_addr()
        .unwrap()
}

fn config(backends: &[SocketAddr]) -> Config {
    let listen = "127.0.0.1:0".parse().unwrap();
    Config {
        listen,
        backends: backends.to_vec(),
        max_in_flight: 100,
        answer_ms: 1000,
        check_ms: 50,
    }
}

async fn read(door: &Doorman, path: &str) -> (u16, String) {
    let answer = reqwest::get(format!("http://{}{path}", door.address))
        .await
        .unwrap();
    (answer.status().as_u16(), answer.text().await.unwrap())
}

#[tokio::test]
async fn both_get_work() {
    let door = Doorman::start(config(&[till("a").await.0, till("b").await.0]))
        .await
        .unwrap();
    let mut seen = std::collections::BTreeSet::new();
    for _ in 0..50 {
        seen.insert(read(&door, "/").await.1);
    }
    assert_eq!(Vec::from_iter(seen), ["a", "b"]);
}

#[tokio::test]
async fn guests_do_not_notice_a_dead_backend() {
    let door = Doorman::start(config(&[till("a").await.0, nobody().await]))
        .await
        .unwrap();
    for _ in 0..50 {
        assert_eq!(read(&door, "/").await, (200, "a".into()));
    }
    sleep(Duration::from_millis(300)).await;
    let up: Vec<_> = door
        .settings()
        .pool
        .backends()
        .iter()
        .map(|b| b.is_up())
        .collect();
    assert_eq!(up, [true, false]);
}

#[tokio::test]
async fn an_order_is_not_repeated() {
    let ((a, orders_a), (b, orders_b)) = (till("a").await, till("b").await);
    let door = Doorman::start(Config {
        answer_ms: 100,
        ..config(&[a, b])
    })
    .await
    .unwrap();
    let answer = reqwest::Client::new()
        .post(format!("http://{}/order", door.address))
        .send()
        .await
        .unwrap();
    assert_eq!(answer.status(), 504);
    assert_eq!(orders_a.load(Relaxed) + orders_b.load(Relaxed), 1);
}

#[tokio::test]
async fn the_backend_learns_who_is_asking() {
    let door = Doorman::start(config(&[till("a").await.0])).await.unwrap();
    assert_eq!(read(&door, "/who").await.1, "127.0.0.1");
}

#[tokio::test]
async fn too_many_are_refused_at_once() {
    let door = Doorman::start(Config {
        max_in_flight: 2,
        ..config(&[till("a").await.0])
    })
    .await
    .unwrap();
    let url = format!("http://{}/slow", door.address);
    let busy = [
        tokio::spawn(reqwest::get(url.clone())),
        tokio::spawn(reqwest::get(url)),
    ];
    sleep(Duration::from_millis(100)).await;
    let start = Instant::now();
    assert_eq!(read(&door, "/").await.0, 503);
    assert!(start.elapsed() < Duration::from_millis(100));
    for one in busy {
        assert_eq!(one.await.unwrap().unwrap().status(), 200);
    }
    assert_eq!(read(&door, "/").await.0, 200);
}

#[tokio::test]
async fn whoever_leaves_is_no_longer_counted() {
    let door = Doorman::start(config(&[till("a").await.0])).await.unwrap();
    let active = || door.settings().pool.backends()[0].active();
    let url = format!("http://{}/slow", door.address);
    let guests: Vec<_> = (0..10)
        .map(|_| tokio::spawn(reqwest::get(url.clone())))
        .collect();
    sleep(Duration::from_millis(100)).await;
    assert_eq!(active(), 10);
    guests.iter().for_each(|guest| guest.abort());
    sleep(Duration::from_millis(50)).await;
    assert_eq!(active(), 0);
}

#[tokio::test]
async fn a_reload_changes_the_backends_and_loses_nobody() {
    let (a, b) = (till("a").await.0, till("b").await.0);
    let door = Doorman::start(config(&[a])).await.unwrap();
    let slow = tokio::spawn(reqwest::get(format!("http://{}/slow", door.address)));
    sleep(Duration::from_millis(100)).await;
    let listen = door.settings().config.listen;
    door.reload(Config {
        listen,
        ..config(&[b])
    })
    .unwrap();
    assert_eq!(read(&door, "/").await.1, "b");
    assert_eq!(slow.await.unwrap().unwrap().status(), 200);

    assert!(door.reload(config(&[])).is_err());
    assert_eq!(read(&door, "/").await.1, "b");
}

#[tokio::test]
async fn closing_waits_for_the_last_guest() {
    let door = Doorman::start(config(&[till("a").await.0])).await.unwrap();
    let address = door.address;
    let slow = tokio::spawn(reqwest::get(format!("http://{address}/slow")));
    sleep(Duration::from_millis(100)).await;
    door.stop(Duration::from_secs(5)).await.unwrap();
    assert_eq!(slow.await.unwrap().unwrap().status(), 200);
    assert!(reqwest::get(format!("http://{address}/")).await.is_err());
}

/// If the check itself is broken, all look ill. Then it is better to go on.
#[tokio::test]
async fn nobody_healthy_does_not_mean_nobody_works() {
    let app = Router::new().route("/", get(|| async { "still here" })); // no /health
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let address = listener.local_addr().unwrap();
    tokio::spawn(async { axum::serve(listener, app).await.unwrap() });
    let door = Doorman::start(config(&[address])).await.unwrap();
    sleep(Duration::from_millis(300)).await;
    assert!(!door.settings().pool.backends()[0].is_up());
    assert_eq!(read(&door, "/").await, (200, "still here".into()));
}
