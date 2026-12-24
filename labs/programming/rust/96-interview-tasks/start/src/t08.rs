use std::time::Duration;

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
    todo!()
}
