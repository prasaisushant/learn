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
        match self.state {
            State::Closed { .. } => true,
            State::Open { until } => now >= until,
            State::Trying { until } if now >= until => {
                self.state = State::Trying { until: now + PAUSE };
                true
            }
            _ => false,
        }
    }

    pub fn report(&mut self, now: Instant, ok: bool) {
        self.state = match (self.state, ok) {
            (State::Closed { .. } | State::Trying { .. }, true) => State::Closed { failures: 0 },
            (State::Closed { failures }, false) if failures + 1 < FAILURES => {
                State::Closed { failures: failures + 1 }
            }
            (State::Closed { .. } | State::Trying { .. }, false) => State::Open { until: now + PAUSE },
            // A latecomer from before the interruption. It says nothing about now.
            (open @ State::Open { .. }, _) => open,
        };
    }
}
