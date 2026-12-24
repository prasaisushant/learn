use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use supplier::{Breaker, Outcome, Supplier, pause};
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};
use tokio::net::TcpListener;

/// A server with a plan: one status per request, 0 means "hang up without an answer".
/// Remembers the keys that arrive.
async fn server(plan: &'static [u16]) -> (String, Arc<Mutex<Vec<String>>>) {
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let url = format!("http://{}/orders", listener.local_addr().unwrap());
    let keys = Arc::new(Mutex::new(Vec::new()));
    let seen = Arc::clone(&keys);
    tokio::spawn(async move {
        loop {
            let (stream, _) = listener.accept().await.unwrap();
            let mut stream = BufReader::new(stream);
            let (mut line, mut key, mut length) = (String::new(), String::new(), 0);
            while stream.read_line(&mut line).await.unwrap() > 2 {
                let lower = line.to_lowercase();
                if let Some(value) = lower.strip_prefix("idempotency-key:") {
                    key = value.trim().to_string();
                }
                if let Some(value) = lower.strip_prefix("content-length:") {
                    length = value.trim().parse().unwrap();
                }
                line.clear();
            }
            stream.read_exact(&mut vec![0; length]).await.unwrap();
            let number = {
                let mut seen = seen.lock().unwrap();
                seen.push(key);
                seen.len() - 1
            };
            let status = plan.get(number).or(plan.last()).copied().unwrap();
            if status != 0 {
                let answer = format!(
                    "HTTP/1.1 {status} X\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
                );
                stream.write_all(answer.as_bytes()).await.unwrap();
            }
        }
    });
    (url, keys)
}

fn generous() -> Breaker {
    Breaker::new(1000, Duration::from_secs(60))
}

#[test]
fn pauses_grow_up_to_a_limit() {
    let ms = |attempt, chance| pause(attempt, chance).as_millis();
    assert_eq!([1, 2, 3, 4].map(|a| ms(a, 1.0)), [100, 200, 400, 800]);
    assert_eq!(ms(3, 0.5), 200);
    assert_eq!(ms(3, 0.0), 0);
    assert_eq!(ms(50, 1.0), 5000);
    assert_eq!(ms(u32::MAX, 1.0), 5000);
}

#[test]
fn the_breaker_opens_rests_and_tries() {
    let start = Instant::now();
    let at = |s| start + Duration::from_secs(s);
    let mut breaker = Breaker::new(3, Duration::from_secs(10));
    for good in [false, false, true, false, false] {
        assert!(breaker.allows(start));
        breaker.report(good, start);
    }
    assert!(breaker.allows(start), "never three in a row so far");
    breaker.report(false, start);
    assert!(!breaker.allows(at(9)), "open");
    assert!(breaker.allows(at(10)), "one trial");
    assert!(!breaker.allows(at(10)), "only one");
    breaker.report(false, at(11));
    assert!(
        !breaker.allows(at(20)),
        "the trial has failed, so it rests again"
    );
    assert!(breaker.allows(at(21)));
    breaker.report(true, at(21));
    assert!(breaker.allows(at(21)) && breaker.allows(at(21)), "closed");
}

#[tokio::test]
async fn one_order_has_one_key() {
    let (url, keys) = server(&[503, 0, 201]).await;
    let supplier = Supplier::new(&url, 5, generous()).unwrap();
    assert_eq!(supplier.order(20).await, Outcome::Accepted);
    let first = keys.lock().unwrap().clone();
    assert_eq!(first.len(), 3);
    assert!(!first[0].is_empty());
    assert!(first.iter().all(|key| *key == first[0]), "{first:?}");

    assert_eq!(supplier.order(20).await, Outcome::Accepted);
    let all = keys.lock().unwrap().clone();
    assert_ne!(all[3], all[0], "a new order needs a new key");
}

#[tokio::test]
async fn a_clear_no_is_not_repeated() {
    let (url, keys) = server(&[422]).await;
    let supplier = Supplier::new(&url, 5, generous()).unwrap();
    let outcome = supplier.order(20).await;
    assert!(
        matches!(outcome, Outcome::Refused(s) if s == 422),
        "{outcome:?}"
    );
    assert_eq!(keys.lock().unwrap().len(), 1);
}

#[tokio::test]
async fn gives_up_honestly() {
    let (url, keys) = server(&[500]).await;
    let supplier = Supplier::new(&url, 3, generous()).unwrap();
    assert_eq!(supplier.order(20).await, Outcome::Unknown);
    assert_eq!(keys.lock().unwrap().len(), 3);
}

#[tokio::test]
async fn an_open_breaker_protects_the_supplier() {
    let (url, keys) = server(&[500]).await;
    let supplier = Supplier::new(&url, 2, Breaker::new(3, Duration::from_secs(60))).unwrap();
    for _ in 0..20 {
        supplier.order(20).await;
    }
    assert_eq!(supplier.order(20).await, Outcome::NotSent);
    assert_eq!(keys.lock().unwrap().len(), 3);
}
