use std::sync::Arc;
use std::sync::atomic::{AtomicU16, AtomicUsize, Ordering::SeqCst};
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::time::{sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;
use watchman::config::{Kind, Target};
use watchman::state::Health;
use watchman::watch::{Event, Settings, start};
use watchman::{check::check, page};

/// A service for tests, whose answer can be switched.
struct Service {
    address: String,
    status: Arc<AtomicU16>,
    most_guests: Arc<AtomicUsize>,
}

async fn service(delay: Duration) -> Service {
    let listener = TcpListener::bind("127.0.0.1:0").await.expect("a free port");
    let address = listener.local_addr().expect("an address").to_string();
    let status = Arc::new(AtomicU16::new(200));
    let (now, most) = (Arc::new(AtomicUsize::new(0)), Arc::new(AtomicUsize::new(0)));
    let (inside, highest) = (Arc::clone(&status), Arc::clone(&most));
    tokio::spawn(async move {
        while let Ok((mut stream, _)) = listener.accept().await {
            let (status, now, most) = (Arc::clone(&inside), Arc::clone(&now), Arc::clone(&highest));
            tokio::spawn(async move {
                most.fetch_max(now.fetch_add(1, SeqCst) + 1, SeqCst);
                let _ = stream.read(&mut [0; 1024]).await;
                sleep(delay).await;
                now.fetch_sub(1, SeqCst);
                let answer = format!("HTTP/1.1 {} X\r\n\r\n", status.load(SeqCst));
                let _ = stream.write_all(answer.as_bytes()).await;
            });
        }
    });
    Service {
        address,
        status,
        most_guests: most,
    }
}

fn target(name: &str, address: &str) -> Target {
    Target {
        name: name.into(),
        address: address.into(),
        kind: Kind::Http {
            path: "/health".into(),
        },
        every: Duration::from_millis(20),
    }
}

const SETTINGS: Settings = Settings {
    limit: Duration::from_millis(200),
    at_once: 50,
};

#[tokio::test]
async fn single_checks() {
    let quick = service(Duration::ZERO).await;
    let shop = target("shop", &quick.address);
    assert!(check(&shop, SETTINGS.limit).await.is_ok());
    quick.status.store(503, SeqCst);
    assert_eq!(check(&shop, SETTINGS.limit).await, Err("status 503".into()));

    let slow = service(Duration::from_secs(60)).await;
    let result = check(&target("slow", &slow.address), Duration::from_millis(50)).await;
    assert_eq!(result, Err("no answer within 50ms".into()));

    let nobody = check(&target("nobody", "127.0.0.1:1"), SETTINGS.limit).await;
    assert!(nobody.is_err_and(|e| e.starts_with("connect: ")));
}

#[tokio::test]
async fn tells_every_change_once_and_stops() {
    let shop = service(Duration::ZERO).await;
    let (stop, tasks) = (CancellationToken::new(), TaskTracker::new());
    let (mut news, overview) = start(
        vec![target("shop", &shop.address)],
        &SETTINGS,
        &stop,
        &tasks,
    );

    let health = |event: Option<Event>| event.map(|e| e.health);
    assert_eq!(health(news.recv().await), Some(Health::Up));
    shop.status.store(500, SeqCst);
    let down = news.recv().await.expect("an event");
    assert_eq!(
        (down.health, down.reason.as_str()),
        (Health::Down, "status 500")
    );
    assert_eq!(overview.borrow()["shop"].health, Health::Down);
    shop.status.store(200, SeqCst);
    assert_eq!(health(news.recv().await), Some(Health::Up));

    stop.cancel();
    tasks.close();
    assert_eq!(news.recv().await, None);
    let stopped = timeout(Duration::from_secs(2), tasks.wait()).await;
    assert!(stopped.is_ok(), "all tasks must end");
}

#[tokio::test]
async fn never_more_checks_than_allowed() {
    let shop = service(Duration::from_millis(10)).await;
    let targets = (0..40)
        .map(|n| target(&format!("t{n}"), &shop.address))
        .collect();
    let (stop, tasks) = (CancellationToken::new(), TaskTracker::new());
    let settings = Settings {
        at_once: 5,
        ..SETTINGS
    };
    let _news = start(targets, &settings, &stop, &tasks);
    sleep(Duration::from_millis(300)).await;
    stop.cancel();
    let most = shop.most_guests.load(SeqCst);
    assert!((2..=6).contains(&most), "{most} at the same time");
}

#[tokio::test]
async fn shows_the_page() {
    let shop = service(Duration::ZERO).await;
    let listener = TcpListener::bind("127.0.0.1:0").await.expect("a free port");
    let address = listener.local_addr().expect("an address");
    let (stop, tasks) = (CancellationToken::new(), TaskTracker::new());
    let (mut news, overview) = start(
        vec![target("shop", &shop.address)],
        &SETTINGS,
        &stop,
        &tasks,
    );
    tasks.spawn(page::serve(listener, overview, stop.clone(), tasks.clone()));
    news.recv().await.expect("the shop comes up");

    let _silent_guest = TcpStream::connect(address).await.expect("connects");
    let mut guest = TcpStream::connect(address).await.expect("connects");
    guest
        .write_all(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
        .await
        .expect("sends");
    let mut answer = String::new();
    guest.read_to_string(&mut answer).await.expect("reads");
    assert!(answer.starts_with("HTTP/1.1 200 OK"));
    assert!(
        answer.contains("1 addresses, 0 down\nUp       shop"),
        "{answer}"
    );
    stop.cancel();
}

#[tokio::test]
async fn silent_addresses_do_not_stop_the_others() {
    let shop = service(Duration::ZERO).await;
    let silent = service(Duration::from_secs(3600)).await;
    let targets = vec![
        target("silent 1", &silent.address),
        target("silent 2", &silent.address),
        target("shop", &shop.address),
    ];
    let (stop, tasks) = (CancellationToken::new(), TaskTracker::new());
    let settings = Settings {
        limit: Duration::from_millis(50),
        at_once: 2,
    };
    let (mut news, _overview) = start(targets, &settings, &stop, &tasks);
    let shop_is_up = async {
        while let Some(event) = news.recv().await {
            if event.name == "shop" {
                return;
            }
        }
    };
    let result = timeout(Duration::from_secs(3), shop_is_up).await;
    assert!(result.is_ok(), "the shop is never checked");
    stop.cancel();
}
