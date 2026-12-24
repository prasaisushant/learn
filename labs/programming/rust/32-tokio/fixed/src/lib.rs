//! The status page: shows the temperature, and remembers it for a moment.

use std::sync::Mutex;
use std::time::Duration;
use tokio::time::Instant;

/// Asks the machine over a slow cable. The driver is old and not async.
fn read_sensor() -> u32 {
    std::thread::sleep(Duration::from_millis(50));
    92
}

/// Lets the old driver wait where waiting does no harm.
async fn ask_sensor() -> u32 {
    let reading = tokio::task::spawn_blocking(read_sensor).await;
    reading.expect("the driver does not panic")
}

#[derive(Default)]
pub struct Status {
    cache: Mutex<Option<(Instant, u32)>>,
}

impl Status {
    fn cached(&self) -> Option<u32> {
        let cache = self.cache.lock().unwrap();
        let (when, value) = (*cache)?;
        (when.elapsed() < Duration::from_secs(1)).then_some(value)
    }

    /// The temperature, at most one second old.
    pub async fn temperature(&self) -> u32 {
        // The lock is only held inside of `cached`, never across an `.await`.
        if let Some(value) = self.cached() {
            return value;
        }
        let value = ask_sensor().await;
        *self.cache.lock().unwrap() = Some((Instant::now(), value));
        value
    }

    /// The page for one guest. The history is never cached.
    pub async fn page(&self) -> String {
        let now = self.temperature().await;
        let history = ask_sensor().await;
        format!("{now} degrees, before that {history}")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Arc;
    use tokio::task::JoinSet;

    /// One core, like the small machine in the café.
    #[tokio::test]
    async fn twenty_guests_do_not_wait_for_each_other() {
        let status = Arc::new(Status::default());
        let start = Instant::now();
        let mut guests = JoinSet::new();
        for _ in 0..20 {
            let status = Arc::clone(&status);
            guests.spawn(async move { status.page().await });
        }
        for page in guests.join_all().await {
            assert_eq!(page, "92 degrees, before that 92");
        }
        let took = start.elapsed();
        assert!(took < Duration::from_millis(400), "20 guests took {took:?}");
    }
}
