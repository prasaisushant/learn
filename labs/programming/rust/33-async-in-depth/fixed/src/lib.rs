//! Collects orders, and writes them to a slow disk, five at a time.

use std::sync::{Arc, Mutex};
use std::time::Duration;
use tokio::sync::mpsc;
use tokio::task::JoinHandle;
use tokio::time::sleep;

pub type Disk = Arc<Mutex<Vec<u32>>>;

async fn write(disk: &Disk, bundle: &mut Vec<u32>) {
    sleep(Duration::from_millis(20)).await;
    disk.lock().unwrap().append(bundle);
}

/// Works until the door is closed **and** the channel is empty. So it needs no stop signal.
async fn writer(mut orders: mpsc::Receiver<u32>, disk: Disk) {
    let mut bundle = Vec::new();
    while let Some(order) = orders.recv().await {
        bundle.push(order);
        if bundle.len() == 5 {
            write(&disk, &mut bundle).await;
        }
    }
    write(&disk, &mut bundle).await;
    println!("stopped gracefully");
}

pub struct Orders {
    door: Option<mpsc::Sender<u32>>,
    writer: Option<JoinHandle<()>>,
}

impl Orders {
    pub fn new(disk: Disk) -> Self {
        let (door, orders) = mpsc::channel(100);
        let writer = tokio::spawn(writer(orders, disk));
        Self {
            door: Some(door),
            writer: Some(writer),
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
        // First the door: no sender is left, so `recv` gives `None` after the last order.
        self.door = None;
        if let Some(writer) = self.writer.take() {
            writer.await.expect("the writer does not panic");
        }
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
