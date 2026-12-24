//! The heart of a message queue: lends jobs out, and takes them back if nobody reports.

use std::time::{Duration, Instant};

#[derive(Debug, Clone, Copy)]
pub struct Settings {
    /// How long a job is lent out.
    pub lease: Duration,
    /// How often a job is lent out at most.
    pub max_tries: u32,
    /// The pause after the first failure. After each further one, twice as long.
    pub first_pause: Duration,
}

/// What a worker gets.
#[derive(Debug, Clone, PartialEq)]
pub struct Lent {
    /// The number of this one lending. A job that is lent again gets a new one.
    pub receipt: u64,
    pub job: String,
    /// 1 at the first time.
    pub tries: u32,
}

#[derive(Debug)]
pub struct Queue {
    settings: Settings,
    // TODO: which jobs are waiting, which are lent out, which are dead?
}

impl Queue {
    pub fn new(settings: Settings) -> Self {
        Queue { settings }
    }

    pub fn put(&mut self, job: &str) {
        todo!("put {job}")
    }

    /// Lends out the job that has been waiting for the longest and may run now.
    pub fn take(&mut self, now: Instant) -> Option<Lent> {
        todo!("take at {now:?} with {:?}", self.settings)
    }

    /// "Done." `false` if this lending is over already: then somebody else may be at it.
    pub fn ack(&mut self, receipt: u64, now: Instant) -> bool {
        todo!("ack {receipt} at {now:?}")
    }

    /// "I can't." `false` if this lending is over already.
    pub fn nack(&mut self, receipt: u64, now: Instant) -> bool {
        todo!("nack {receipt} at {now:?}")
    }

    /// The jobs that have failed too often.
    pub fn dead(&self) -> &[String] {
        todo!()
    }

    /// Waiting and lent out together.
    pub fn len(&self) -> usize {
        todo!()
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }
}
