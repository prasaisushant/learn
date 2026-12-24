use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering::SeqCst};
use std::time::Duration;
use tasks::t10::Answers;
use tokio::task::JoinSet;
use tokio::time::{Instant, sleep};

#[tokio::test(start_paused = true)]
async fn only_one_question_for_a_hundred() {
    let (answers, asked) = (Arc::new(Answers::default()), Arc::new(AtomicUsize::new(0)));
    let mut guests = JoinSet::new();
    for _ in 0..100 {
        let (answers, asked) = (answers.clone(), asked.clone());
        guests.spawn(async move {
            let ask = || async {
                asked.fetch_add(1, SeqCst);
                sleep(Duration::from_secs(1)).await;
                Ok("350".to_string())
            };
            answers.get("latte", ask).await
        });
    }
    assert!(guests.join_all().await.iter().all(|a| a.as_deref() == Ok("350")));
    assert_eq!(asked.load(SeqCst), 1);
}

#[tokio::test(start_paused = true)]
async fn different_keys_do_not_wait_for_each_other() {
    let answers = Answers::default();
    let start = Instant::now();
    let slow = || async {
        sleep(Duration::from_secs(1)).await;
        Ok("x".to_string())
    };
    let (a, b) = tokio::join!(answers.get("latte", slow), answers.get("tea", slow));
    assert!(a.is_ok() && b.is_ok());
    assert_eq!(start.elapsed().as_secs(), 1);
}

#[tokio::test]
async fn errors_are_not_remembered() {
    let answers = Answers::default();
    assert!(answers.get("latte", || async { Err("no network".to_string()) }).await.is_err());
    let second = answers.get("latte", || async { Ok("350".to_string()) }).await;
    assert_eq!(second.as_deref(), Ok("350"));
}
