use std::pin::{Pin, pin};
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};
use std::thread::{self, Thread};

struct ThreadBell(Thread);

impl Wake for ThreadBell {
    fn wake(self: Arc<Self>) {
        self.0.unpark();
    }
}

pub fn block_on<F: Future>(future: F) -> F::Output {
    let mut future = pin!(future);
    let waker = Waker::from(Arc::new(ThreadBell(thread::current())));
    let mut context = Context::from_waker(&waker);
    loop {
        if let Poll::Ready(value) = future.as_mut().poll(&mut context) {
            return value;
        }
        // If the bell has already rung, this returns at once.
        thread::park();
    }
}

struct Shared<T> {
    value: Option<T>,
    closed: bool,
    waker: Option<Waker>,
}

pub struct Sender<T>(Arc<Mutex<Shared<T>>>);
pub struct Receiver<T>(Arc<Mutex<Shared<T>>>);

pub fn oneshot<T>() -> (Sender<T>, Receiver<T>) {
    let shared = Arc::new(Mutex::new(Shared {
        value: None,
        closed: false,
        waker: None,
    }));
    (Sender(Arc::clone(&shared)), Receiver(shared))
}

impl<T> Sender<T> {
    pub fn send(self, value: T) {
        self.0.lock().unwrap().value = Some(value);
        // At the end, `self` is dropped, and `drop` rings the bell.
    }
}

impl<T> Drop for Sender<T> {
    fn drop(&mut self) {
        let waker = {
            let mut shared = self.0.lock().unwrap();
            shared.closed = true;
            shared.waker.take()
        };
        // Ring without the lock, so that whoever wakes up does not have to wait for it.
        if let Some(waker) = waker {
            waker.wake();
        }
    }
}

impl<T> Future for Receiver<T> {
    type Output = Option<T>;

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Option<T>> {
        let mut shared = self.0.lock().unwrap();
        if shared.closed {
            return Poll::Ready(shared.value.take());
        }
        // Always the newest bell.
        shared.waker = Some(cx.waker().clone());
        Poll::Pending
    }
}

#[derive(Debug, PartialEq)]
pub enum Either<A, B> {
    Left(A),
    Right(B),
}

pub async fn race<A: Future, B: Future>(a: A, b: B) -> Either<A::Output, B::Output> {
    let (mut a, mut b) = (pin!(a), pin!(b));
    std::future::poll_fn(move |cx| {
        if let Poll::Ready(value) = a.as_mut().poll(cx) {
            return Poll::Ready(Either::Left(value));
        }
        b.as_mut().poll(cx).map(Either::Right)
    })
    .await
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
