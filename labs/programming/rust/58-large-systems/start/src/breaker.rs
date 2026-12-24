use std::time::{Duration, Instant};

/// So many failures in a row, and nobody is let through any more.
const FAILURES: u32 = 5;
/// After this pause, a single one may try.
const PAUSE: Duration = Duration::from_secs(5);

#[derive(Clone, Copy, Debug, PartialEq)]
enum State {
    /// Current flows. So many failures in a row.
    Closed { failures: u32 },
    /// Interrupted until then.
    Open { until: Instant },
    /// One is on the way to look. If it does not come back, the next one may go after this.
    Trying { until: Instant },
}

/// Like a fuse: it interrupts when something behind it is broken. No clock inside, the time is given.
pub struct Breaker {
    state: State,
}

impl Default for Breaker {
    fn default() -> Self {
        Breaker { state: State::Closed { failures: 0 } }
    }
}

impl Breaker {
    pub fn allows(&mut self, now: Instant) -> bool {
        todo!("{:?} {now:?} {PAUSE:?}", self.state)
    }

    pub fn report(&mut self, now: Instant, ok: bool) {
        todo!("{:?} {now:?} {ok} {FAILURES}", self.state)
    }
}
