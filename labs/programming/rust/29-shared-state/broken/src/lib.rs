//! Milk and beans of the café.

use std::sync::Mutex;
use std::thread;
use std::time::Duration;

pub struct Stock {
    milk: Mutex<u32>,
    beans: Mutex<u32>,
}

/// The slow display beside the machine.
fn show(_text: &str) {
    thread::sleep(Duration::from_micros(20));
}

impl Stock {
    pub fn new(milk: u32, beans: u32) -> Self {
        Self {
            milk: Mutex::new(milk),
            beans: Mutex::new(beans),
        }
    }

    /// Takes milk and beans for one Latte. Gives `false` if something is missing.
    pub fn sell_latte(&self) -> bool {
        let mut milk = self.milk.lock().unwrap();
        show("milk is there");
        let mut beans = self.beans.lock().unwrap();
        if *milk < 250 || *beans < 18 {
            return false;
        }
        *milk -= 250;
        *beans -= 18;
        true
    }

    pub fn deliver(&self, more_milk: u32, more_beans: u32) {
        let mut beans = self.beans.lock().unwrap();
        *beans += more_beans;
        show("beans have come");
        *self.milk.lock().unwrap() += more_milk;
    }

    pub fn report(&self) -> (u32, u32) {
        let milk = *self.milk.lock().unwrap();
        let beans = *self.beans.lock().unwrap();
        (milk, beans)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::{Arc, mpsc};
    use std::thread;
    use std::time::Duration;

    /// Runs the task in a thread of its own. If it hangs, the test fails after 5 seconds.
    fn within_five_seconds(task: impl FnOnce() + Send + 'static) {
        let (done, wait) = mpsc::channel();
        thread::spawn(move || {
            task();
            let _ = done.send(());
        });
        let result = wait.recv_timeout(Duration::from_secs(5));
        assert_eq!(result, Ok(()), "somebody is stuck");
    }

    #[test]
    fn delivery_while_guests_order() {
        within_five_seconds(|| {
            let stock = Arc::new(Stock::new(0, 0));
            let deliveries = Arc::clone(&stock);
            let delivery = thread::spawn(move || {
                for _ in 0..2_000 {
                    deliveries.deliver(250, 18);
                }
            });
            let mut sold = 0;
            while sold < 2_000 {
                sold += u32::from(stock.sell_latte());
            }
            delivery.join().expect("the delivery is complete");
            assert_eq!(stock.report(), (0, 0));
        });
    }

    #[test]
    fn the_report_shows_one_moment() {
        within_five_seconds(|| {
            let stock = Arc::new(Stock::new(0, 0));
            let deliveries = Arc::clone(&stock);
            let delivery = thread::spawn(move || {
                for _ in 0..3_000 {
                    deliveries.deliver(250, 18);
                }
            });
            while !delivery.is_finished() {
                let (milk, beans) = stock.report();
                assert_eq!(
                    milk / 250,
                    beans / 18,
                    "milk and beans from different moments"
                );
            }
        });
    }
}
