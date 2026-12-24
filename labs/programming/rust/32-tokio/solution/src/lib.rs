use std::sync::Arc;
use std::time::Duration;
use tokio::sync::{Semaphore, mpsc};
use tokio::task::JoinHandle;
use tokio::time::{Instant, MissedTickBehavior, interval_at, sleep, sleep_until, timeout};

pub async fn check_all<F, Fut>(
    addresses: Vec<String>,
    at_once: usize,
    limit: Duration,
    check: F,
) -> Vec<Option<u32>>
where
    F: Fn(String) -> Fut,
    Fut: Future<Output = u32> + Send + 'static,
{
    let tickets = Arc::new(Semaphore::new(at_once.max(1)));
    let mut tasks = Vec::new();
    for address in addresses {
        let ticket = Arc::clone(&tickets).acquire_owned().await;
        let ticket = ticket.expect("the semaphore is never closed");
        let work = check(address);
        tasks.push(tokio::spawn(async move {
            let result = timeout(limit, work).await.ok();
            drop(ticket);
            result
        }));
    }
    let mut results = Vec::new();
    for task in tasks {
        // A check that panics counts as "no answer".
        results.push(task.await.ok().flatten());
    }
    results
}

pub async fn retry<T, E, Fut>(
    times: u32,
    first_pause: Duration,
    action: impl Fn() -> Fut,
) -> Result<T, E>
where
    Fut: Future<Output = Result<T, E>>,
{
    let mut pause = first_pause;
    for _ in 1..times {
        if let Ok(value) = action().await {
            return Ok(value);
        }
        sleep(pause).await;
        pause *= 2;
    }
    action().await
}

pub async fn collect(
    mut orders: mpsc::Receiver<u32>,
    size: usize,
    longest_wait: Duration,
    bundles: mpsc::Sender<Vec<u32>>,
) {
    loop {
        // Without a first order, there is no clock to watch.
        let Some(first) = orders.recv().await else {
            return;
        };
        let deadline = Instant::now() + longest_wait;
        let mut bundle = vec![first];
        while bundle.len() < size {
            tokio::select! {
                order = orders.recv() => match order {
                    Some(order) => bundle.push(order),
                    None => break,
                },
                () = sleep_until(deadline) => break,
            }
        }
        if bundles.send(bundle).await.is_err() {
            return;
        }
    }
}

pub struct Ticker(JoinHandle<()>);

impl Ticker {
    pub fn start(every: Duration, mut action: impl FnMut() + Send + 'static) -> Self {
        Self(tokio::spawn(async move {
            let mut clock = interval_at(Instant::now() + every, every);
            clock.set_missed_tick_behavior(MissedTickBehavior::Delay);
            loop {
                clock.tick().await;
                action();
            }
        }))
    }

    pub fn is_running(&self) -> bool {
        !self.0.is_finished()
    }
}

impl Drop for Ticker {
    fn drop(&mut self) {
        self.0.abort();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;
    use std::sync::Arc as Shared;
    use std::sync::atomic::{AtomicU32, Ordering::SeqCst};
    use tokio::time::Instant as Now;

    fn ms(n: u64) -> Duration {
        Duration::from_millis(n)
    }

    #[tokio::test(start_paused = true)]
    async fn checks_in_groups() {
        let start = Now::now();
        let addresses = ["100", "30", "9000", "20"].map(String::from).to_vec();
        let check = |a: String| async move {
            let n: u32 = a.parse().unwrap();
            tokio::time::sleep(ms(n.into())).await;
            n
        };
        let result = check_all(addresses, 2, ms(500), check).await;
        assert_eq!(result, [Some(100), Some(30), None, Some(20)]);
        let took = start.elapsed();
        assert!(took >= ms(530) && took < ms(560), "{took:?}");
    }

    #[tokio::test(start_paused = true)]
    async fn tries_again_with_growing_pauses() {
        let start = Now::now();
        let tries = Cell::new(0);
        let action = || {
            tries.set(tries.get() + 1);
            let result = if tries.get() == 4 {
                Ok("there")
            } else {
                Err(tries.get())
            };
            async move { result }
        };
        assert_eq!(retry(5, ms(100), action).await, Ok("there"));
        assert_eq!(start.elapsed().as_millis() / 10 * 10, 700);

        let start = Now::now();
        tries.set(10);
        assert_eq!(retry(3, ms(100), action).await, Err(13));
        assert_eq!(start.elapsed().as_millis() / 10 * 10, 300);
    }

    #[tokio::test(start_paused = true)]
    async fn makes_bundles() {
        let (sender, orders) = mpsc::channel(100);
        let (bundles, mut result) = mpsc::channel(100);
        tokio::spawn(collect(orders, 3, ms(50), bundles));
        for n in 1..=4 {
            sender.send(n).await.unwrap();
        }
        assert_eq!(result.recv().await, Some(vec![1, 2, 3]));
        let start = Now::now();
        assert_eq!(result.recv().await, Some(vec![4]));
        assert!(start.elapsed() >= ms(49) && start.elapsed() < ms(60));

        // The clock begins with the first order, not with the newest one.
        for n in 5..=6 {
            sender.send(n).await.unwrap();
            tokio::time::sleep(ms(30)).await;
        }
        assert_eq!(result.recv().await, Some(vec![5, 6]));

        sender.send(7).await.unwrap();
        drop(sender);
        assert_eq!(result.recv().await, Some(vec![7]));
        assert_eq!(result.recv().await, None);
    }

    #[tokio::test(start_paused = true)]
    async fn ticks_until_dropped() {
        let count = Shared::new(AtomicU32::new(0));
        let inside = Shared::clone(&count);
        let ticker = Ticker::start(ms(100), move || {
            inside.fetch_add(1, SeqCst);
        });
        tokio::time::sleep(ms(350)).await;
        assert_eq!(count.load(SeqCst), 3);
        assert!(ticker.is_running());
        drop(ticker);
        tokio::time::sleep(ms(500)).await;
        assert_eq!(count.load(SeqCst), 3);
    }
}
