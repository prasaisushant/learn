//! Milk and beans of the café.

use std::sync::Mutex;
use std::thread;
use std::time::Duration;

struct Amounts {
    milk: u32,
    beans: u32,
}

/// What belongs together lies behind one lock.
pub struct Stock {
    amounts: Mutex<Amounts>,
}

/// The slow display beside the machine. Never call it while you hold the lock.
fn show(_text: &str) {
    thread::sleep(Duration::from_micros(20));
}

impl Stock {
    pub fn new(milk: u32, beans: u32) -> Self {
        Self {
            amounts: Mutex::new(Amounts { milk, beans }),
        }
    }

    /// Takes milk and beans for one Latte. Gives `false` if something is missing.
    pub fn sell_latte(&self) -> bool {
        let enough = {
            let mut now = self.amounts.lock().unwrap();
            let enough = now.milk >= 250 && now.beans >= 18;
            if enough {
                now.milk -= 250;
                now.beans -= 18;
            }
            enough
        };
        show(if enough {
            "taken"
        } else {
            "something is missing"
        });
        enough
    }

    pub fn deliver(&self, more_milk: u32, more_beans: u32) {
        {
            let mut now = self.amounts.lock().unwrap();
            now.milk += more_milk;
            now.beans += more_beans;
        }
        show("milk and beans have come");
    }

    pub fn report(&self) -> (u32, u32) {
        let now = self.amounts.lock().unwrap();
        (now.milk, now.beans)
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
