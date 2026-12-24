use std::sync::{Condvar, Mutex, PoisonError};

pub struct Gate {
    free: Mutex<usize>,
    changed: Condvar,
}

#[must_use = "the place is free again as soon as the pass is dropped"]
pub struct Pass<'a> {
    gate: &'a Gate,
}

impl Gate {
    pub fn new(n: usize) -> Self {
        Self {
            free: Mutex::new(n),
            changed: Condvar::new(),
        }
    }

    pub fn enter(&self) -> Pass<'_> {
        // The number is always right, so a poisoned lock does no harm here.
        let free = self.free.lock().unwrap_or_else(PoisonError::into_inner);
        let mut free = self
            .changed
            .wait_while(free, |free| *free == 0)
            .unwrap_or_else(PoisonError::into_inner);
        *free -= 1;
        Pass { gate: self }
    }
}

impl Drop for Pass<'_> {
    fn drop(&mut self) {
        let free = self.gate.free.lock();
        *free.unwrap_or_else(PoisonError::into_inner) += 1;
        self.gate.changed.notify_one();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::thread;
    use std::time::Duration;

    #[test]
    fn never_more_than_allowed() {
        let gate = Gate::new(3);
        let inside_and_most = Mutex::new((0, 0));
        thread::scope(|s| {
            for _ in 0..12 {
                s.spawn(|| {
                    let _pass = gate.enter();
                    {
                        let mut now = inside_and_most.lock().expect("fine");
                        now.0 += 1;
                        now.1 = now.1.max(now.0);
                    }
                    thread::sleep(Duration::from_millis(10));
                    inside_and_most.lock().expect("fine").0 -= 1;
                });
            }
        });
        assert_eq!(*inside_and_most.lock().expect("fine"), (0, 3));
    }

    #[test]
    fn a_panic_gives_the_place_back() {
        let gate = Gate::new(1);
        thread::scope(|s| {
            let failed = s.spawn(|| {
                let _pass = gate.enter();
                panic!("on purpose");
            });
            assert!(failed.join().is_err());
        });
        let _pass = gate.enter();
    }
}
