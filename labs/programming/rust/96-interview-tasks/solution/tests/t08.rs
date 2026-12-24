use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering::SeqCst};
use std::time::Duration;
use tasks::t08::ask_all;
use tokio::time::{Instant, sleep, timeout};

fn names(n: usize) -> Vec<String> {
    (0..n).map(|i| format!("café {i}")).collect()
}

#[tokio::test(start_paused = true)]
async fn order_and_limit() {
    let (now, most) = (Arc::new(AtomicUsize::new(0)), Arc::new(AtomicUsize::new(0)));
    let start = Instant::now();
    let answers = ask_all(names(20), 5, Duration::from_secs(9), |name| {
        let (now, most) = (now.clone(), most.clone());
        async move {
            most.fetch_max(now.fetch_add(1, SeqCst) + 1, SeqCst);
            sleep(Duration::from_secs(1)).await;
            now.fetch_sub(1, SeqCst);
            name
        }
    })
    .await;
    assert_eq!(answers, names(20).into_iter().map(Some).collect::<Vec<_>>());
    assert_eq!(most.load(SeqCst), 5);
    assert_eq!(start.elapsed().as_secs(), 4);
}

#[tokio::test(start_paused = true)]
async fn waiting_for_a_place_is_not_being_late() {
    let answers = ask_all(names(3), 1, Duration::from_secs(2), |name| async move {
        sleep(Duration::from_secs(if name.ends_with('1') { 60 } else { 1 })).await;
        name
    })
    .await;
    assert_eq!(answers, [Some("café 0".into()), None, Some("café 2".into())]);
}

#[tokio::test(start_paused = true)]
async fn nothing_goes_on_running() {
    let done = Arc::new(AtomicUsize::new(0));
    let work = ask_all(names(3), 3, Duration::from_secs(9), |name| {
        let done = done.clone();
        async move {
            sleep(Duration::from_secs(5)).await;
            done.fetch_add(1, SeqCst);
            name
        }
    });
    assert!(timeout(Duration::from_secs(1), work).await.is_err());
    sleep(Duration::from_secs(20)).await;
    assert_eq!(done.load(SeqCst), 0);
}
