use std::pin::Pin;
use std::task::{Context, Poll};

pub fn block_on<F: Future>(_future: F) -> F::Output {
    todo!("ask, sleep, ask again")
}

pub struct Sender<T>(Option<T>);
pub struct Receiver<T>(Option<T>);

pub fn oneshot<T>() -> (Sender<T>, Receiver<T>) {
    todo!("two ends with something in common")
}

impl<T> Sender<T> {
    pub fn send(self, _value: T) {
        todo!("put it down and ring, {}", self.0.is_some())
    }
}

impl<T> Future for Receiver<T> {
    type Output = Option<T>;

    fn poll(self: Pin<&mut Self>, _cx: &mut Context<'_>) -> Poll<Option<T>> {
        todo!("look, and leave the bell, {}", self.0.is_some())
    }
}

#[derive(Debug, PartialEq)]
pub enum Either<A, B> {
    Left(A),
    Right(B),
}

pub async fn race<A: Future, B: Future>(_a: A, _b: B) -> Either<A::Output, B::Output> {
    todo!("the quicker one wins")
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;
    use std::time::Duration;

    /// Counts how often the future inside is asked.
    async fn counted<F: Future>(count: &Cell<u32>, future: F) -> F::Output {
        let mut future = std::pin::pin!(future);
        std::future::poll_fn(|cx| {
            count.set(count.get() + 1);
            future.as_mut().poll(cx)
        })
        .await
    }

    fn after<T: Send + 'static>(ms: u64, value: T) -> Receiver<T> {
        let (sender, receiver) = oneshot();
        std::thread::spawn(move || {
            std::thread::sleep(Duration::from_millis(ms));
            sender.send(value);
        });
        receiver
    }

    #[test]
    fn a_ready_future() {
        assert_eq!(block_on(async { 6 * 7 }), 42);
    }

    #[test]
    fn waits_without_asking_in_circles() {
        let count = Cell::new(0);
        assert_eq!(block_on(counted(&count, after(50, "soup"))), Some("soup"));
        assert!(count.get() <= 3, "asked {} times", count.get());
    }

    #[test]
    fn already_there() {
        let (sender, receiver) = oneshot();
        sender.send(5);
        assert_eq!(block_on(receiver), Some(5));
    }

    #[test]
    fn the_sender_goes_away() {
        let (sender, receiver) = oneshot::<u32>();
        std::thread::spawn(move || {
            std::thread::sleep(Duration::from_millis(20));
            drop(sender);
        });
        assert_eq!(block_on(receiver), None);
    }

    #[test]
    fn the_quicker_one_wins() {
        let result = block_on(race(after(300, "slow"), after(20, 7)));
        assert_eq!(result, Either::Right(Some(7)));
        assert_eq!(block_on(race(async { 1 }, async { 2 })), Either::Left(1));
    }

    #[test]
    fn one_after_the_other() {
        let sum = block_on(async {
            let mut sum = 0;
            for n in 1..=5 {
                sum += after(5, n).await.unwrap_or(0);
            }
            sum
        });
        assert_eq!(sum, 15);
    }
}
