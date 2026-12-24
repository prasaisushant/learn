use std::sync::{Arc, Mutex};
use std::time::Duration;
use tokio::io::{AsyncRead, AsyncReadExt};
use tokio::sync::mpsc;
use tokio::time::{sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;

#[derive(Debug, PartialEq)]
pub struct Closed;

#[derive(Default)]
pub struct Kitchen {
    book: Arc<Mutex<Vec<String>>>,
    closing: CancellationToken,
    orders: TaskTracker,
}

impl Kitchen {
    pub fn new() -> Self {
        Self::default()
    }

    pub async fn order(&self, drink: &str) -> Result<String, Closed> {
        if self.closing.is_cancelled() {
            return Err(Closed);
        }
        let (drink, book) = (drink.to_string(), Arc::clone(&self.book));
        // A task of its own: if the guest leaves, the work still goes on.
        let task = self.orders.spawn(async move {
            sleep(Duration::from_millis(100)).await;
            book.lock().unwrap().push(drink.clone());
            format!("hot {drink}")
        });
        Ok(task.await.expect("brewing does not panic"))
    }

    pub fn book(&self) -> Vec<String> {
        self.book.lock().unwrap().clone()
    }

    pub async fn close(&self, limit: Duration) -> usize {
        self.closing.cancel();
        self.orders.close();
        // Whether it was in time or not: the tracker knows how many are left.
        let _ = timeout(limit, self.orders.wait()).await;
        self.orders.len()
    }
}

pub async fn read_messages(mut line: impl AsyncRead + Unpin, sender: mpsc::Sender<[u8; 4]>) {
    let mut message = [0; 4];
    // Not cancel safe, but nobody cuts here: this loop is a task of its own.
    while line.read_exact(&mut message).await.is_ok() {
        if sender.send(message).await.is_err() {
            return;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Arc as Shared;
    use tokio::io::AsyncWriteExt;
    use tokio::time::{interval, sleep as pause, timeout as within};

    fn ms(n: u64) -> Duration {
        Duration::from_millis(n)
    }

    #[tokio::test(start_paused = true)]
    async fn brews_and_writes_down() {
        let kitchen = Kitchen::new();
        assert_eq!(kitchen.order("Tea").await, Ok("hot Tea".to_string()));
        assert_eq!(kitchen.book(), ["Tea"]);
    }

    #[tokio::test(start_paused = true)]
    async fn the_guest_leaves_but_the_order_stays() {
        let kitchen = Kitchen::new();
        assert!(within(ms(50), kitchen.order("Latte")).await.is_err());
        pause(ms(100)).await;
        assert_eq!(kitchen.book(), ["Latte"]);
    }

    #[tokio::test(start_paused = true)]
    async fn closes_politely() {
        let kitchen = Shared::new(Kitchen::new());
        let inside = Shared::clone(&kitchen);
        let guest = tokio::spawn(async move { inside.order("Mocha").await });
        pause(ms(10)).await;
        assert_eq!(kitchen.close(ms(5_000)).await, 0);
        assert_eq!(kitchen.book(), ["Mocha"]);
        assert_eq!(guest.await.unwrap(), Ok("hot Mocha".to_string()));
        assert_eq!(kitchen.order("Tea").await, Err(Closed));
    }

    #[tokio::test(start_paused = true)]
    async fn does_not_wait_for_ever() {
        let kitchen = Kitchen::new();
        for _ in 0..3 {
            assert!(within(ms(1), kitchen.order("Tea")).await.is_err());
        }
        assert_eq!(kitchen.close(ms(20)).await, 3);
    }

    #[tokio::test(start_paused = true)]
    async fn no_message_is_cut_in_two() {
        let (mut writer, line) = tokio::io::duplex(64);
        let (sender, mut messages) = mpsc::channel(8);
        tokio::spawn(read_messages(line, sender));
        tokio::spawn(async move {
            for part in ["la", "tte", "tea!", "m", "ocha"] {
                writer.write_all(part.as_bytes()).await.unwrap();
                pause(ms(50)).await;
            }
        });
        let mut clock = interval(ms(7));
        let mut all = Vec::new();
        loop {
            tokio::select! {
                message = messages.recv() => match message {
                    Some(m) => all.push(String::from_utf8_lossy(&m).to_string()),
                    None => break,
                },
                _ = clock.tick() => {}
            }
        }
        assert_eq!(all, ["latt", "etea", "!moc"]);
    }
}
