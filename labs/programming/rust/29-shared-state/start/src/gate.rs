use std::marker::PhantomData;

pub struct Gate {}

pub struct Pass<'a> {
    gate: PhantomData<&'a Gate>, // replace this
}

impl Gate {
    pub fn new(n: usize) -> Self {
        todo!("room for {n}")
    }

    pub fn enter(&self) -> Pass<'_> {
        todo!("wait until there is room")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Mutex;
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
