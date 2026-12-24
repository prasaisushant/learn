use std::sync::Arc;
use std::time::Duration;
use tokio::sync::Semaphore;
use tokio::task::JoinSet;
use tokio::time::timeout;

/// Asks all addresses, at most `at_once` at the same time, each one for at most `patience`.
/// `None` stands for an answer that came too late. The results keep the order.
/// If nobody waits for the result any more, all running questions end.
pub async fn ask_all<F, Fut>(
    addresses: Vec<String>,
    at_once: usize,
    patience: Duration,
    ask: F,
) -> Vec<Option<String>>
where
    F: Fn(String) -> Fut,
    Fut: Future<Output = String> + Send + 'static,
{
    let mut results = vec![None; addresses.len()];
    let places = Arc::new(Semaphore::new(at_once));
    let mut tasks = JoinSet::new();
    for (index, address) in addresses.into_iter().enumerate() {
        let question = ask(address);
        let places = places.clone();
        tasks.spawn(async move {
            let _place = places.acquire_owned().await.expect("nobody closes it");
            (index, timeout(patience, question).await.ok())
        });
    }
    while let Some(done) = tasks.join_next().await {
        let (index, answer) = done.expect("a question has panicked");
        results[index] = answer;
    }
    results
}
