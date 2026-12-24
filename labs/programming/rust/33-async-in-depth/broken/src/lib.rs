//! Collects orders, and writes them to a slow disk, five at a time.

use std::sync::{Arc, Mutex};
use std::time::Duration;
use tokio::sync::mpsc;
use tokio::task::JoinHandle;
use tokio::time::sleep;
use tokio_util::sync::CancellationToken;

pub type Disk = Arc<Mutex<Vec<u32>>>;

async fn write(disk: &Disk, bundle: &mut Vec<u32>) {
    sleep(Duration::from_millis(20)).await;
    disk.lock().unwrap().append(bundle);
}

async fn writer(mut orders: mpsc::Receiver<u32>, disk: Disk, stop: CancellationToken) {
    let mut bundle = Vec::new();
    loop {
        tokio::select! {
            order = orders.recv() => {
                let Some(order) = order else { return };
                bundle.push(order);
                if bundle.len() == 5 {
                    write(&disk, &mut bundle).await;
                }
            }
            () = stop.cancelled() => {
                println!("stopped gracefully");
                return;
            }
        }
    }
}

pub struct Orders {
    door: Option<mpsc::Sender<u32>>,
    writer: Option<JoinHandle<()>>,
    stop: CancellationToken,
}

impl Orders {
    pub fn new(disk: Disk) -> Self {
        let (door, orders) = mpsc::channel(100);
        let stop = CancellationToken::new();
        let writer = tokio::spawn(writer(orders, disk, stop.clone()));
        Self {
            door: Some(door),
            writer: Some(writer),
            stop,
        }
    }

    /// Gives `true` if the order was accepted. From then on, it must not get lost.
    pub async fn accept(&self, order: u32) -> bool {
        match &self.door {
            Some(door) => door.send(order).await.is_ok(),
            None => false,
        }
    }

    pub async fn stop(&mut self) {
        self.stop.cancel();
        if let Some(writer) = self.writer.take() {
            writer.await.expect("the writer does not panic");
        }
        self.door = None;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test(start_paused = true)]
    async fn no_accepted_order_gets_lost() {
        let disk = Disk::default();
        let mut orders = Orders::new(Arc::clone(&disk));
        for order in 1..=17 {
            assert!(orders.accept(order).await);
        }
        sleep(Duration::from_millis(30)).await;
        orders.stop().await;
        assert!(!orders.accept(99).await, "the door is closed");
        assert_eq!(*disk.lock().unwrap(), (1..=17).collect::<Vec<_>>());
    }
}
