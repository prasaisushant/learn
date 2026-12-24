//! Two tables, one timer for the soup.

use std::pin::{Pin, pin};
use std::sync::{Arc, Condvar, Mutex};
use std::task::{Context, Poll, Wake, Waker};
use std::thread;
use std::time::Duration;

#[derive(Default)]
struct Shared {
    done: bool,
    waker: Option<Waker>,
}

/// Rings when the time is over.
struct Timer(Arc<Mutex<Shared>>);

impl Timer {
    fn new(ms: u64) -> Self {
        let shared = Arc::new(Mutex::new(Shared::default()));
        let clock = Arc::clone(&shared);
        thread::spawn(move || {
            thread::sleep(Duration::from_millis(ms));
            let mut shared = clock.lock().unwrap();
            shared.done = true;
            if let Some(waker) = shared.waker.take() {
                waker.wake();
            }
        });
        Self(shared)
    }
}

impl Future for Timer {
    type Output = ();

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        let mut shared = self.0.lock().unwrap();
        if shared.done {
            return Poll::Ready(());
        }
        shared.waker = Some(cx.waker().clone()); // always the newest bell
        Poll::Pending
    }
}

/// Each `block_on` has a bell of its own.
#[derive(Default)]
struct Bell {
    rung: Mutex<bool>,
    changed: Condvar,
}

impl Wake for Bell {
    fn wake(self: Arc<Self>) {
        *self.rung.lock().unwrap() = true;
        self.changed.notify_one();
    }
}

fn block_on<F: Future>(future: F) -> F::Output {
    let mut future = pin!(future);
    let bell = Arc::new(Bell::default());
    let waker = Waker::from(Arc::clone(&bell));
    loop {
        if let Poll::Ready(value) = future.as_mut().poll(&mut Context::from_waker(&waker)) {
            return value;
        }
        let rung = bell.rung.lock().unwrap();
        *bell.changed.wait_while(rung, |r| !*r).unwrap() = false;
    }
}

/// Waits for the first of the two.
async fn first_of(a: &mut Timer, b: &mut Timer) -> u32 {
    std::future::poll_fn(|cx| {
        if Pin::new(&mut *a).poll(cx).is_ready() {
            Poll::Ready(1)
        } else {
            Pin::new(&mut *b).poll(cx).map(|()| 2)
        }
    })
    .await
}

fn main() {
    let (mut one, mut two) = (Timer::new(50), Timer::new(200));
    println!("table {}: soup", block_on(first_of(&mut one, &mut two)));
    block_on(two);
    println!("table 2: soup");
}
