//! The heart of a message queue: lends jobs out, and takes them back if nobody reports.

use std::collections::{BTreeMap, VecDeque};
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
struct Waiting {
    job: String,
    tries: u32,
    not_before: Option<Instant>,
}

#[derive(Debug)]
struct Out {
    job: String,
    tries: u32,
    until: Instant,
}

#[derive(Debug)]
pub struct Queue {
    settings: Settings,
    waiting: VecDeque<Waiting>,
    /// By receipt.
    out: BTreeMap<u64, Out>,
    dead: Vec<String>,
    last_receipt: u64,
}

impl Queue {
    pub fn new(settings: Settings) -> Self {
        Queue {
            settings,
            waiting: VecDeque::new(),
            out: BTreeMap::new(),
            dead: Vec::new(),
            last_receipt: 0,
        }
    }

    pub fn put(&mut self, job: &str) {
        self.waiting.push_back(Waiting {
            job: job.into(),
            tries: 0,
            not_before: None,
        });
    }

    /// Lends out the job that has been waiting for the longest and may run now.
    pub fn take(&mut self, now: Instant) -> Option<Lent> {
        self.take_back_overdue(now);
        let ready = |w: &Waiting| w.not_before.is_none_or(|time| time <= now);
        let place = self.waiting.iter().position(ready)?;
        let Waiting { job, tries, .. } = self.waiting.remove(place)?;
        let tries = tries + 1;
        self.last_receipt += 1;
        let out = Out {
            job: job.clone(),
            tries,
            until: now + self.settings.lease,
        };
        self.out.insert(self.last_receipt, out);
        Some(Lent {
            receipt: self.last_receipt,
            job,
            tries,
        })
    }

    /// "Done." `false` if this lending is over already: then somebody else may be at it.
    pub fn ack(&mut self, receipt: u64, now: Instant) -> bool {
        self.take_back_overdue(now);
        self.out.remove(&receipt).is_some()
    }

    /// "I can't." `false` if this lending is over already.
    pub fn nack(&mut self, receipt: u64, now: Instant) -> bool {
        self.take_back_overdue(now);
        match self.out.remove(&receipt) {
            Some(out) => {
                self.give_back(out, now);
                true
            }
            None => false,
        }
    }

    /// The jobs that have failed too often.
    pub fn dead(&self) -> &[String] {
        &self.dead
    }

    /// Waiting and lent out together.
    pub fn len(&self) -> usize {
        self.waiting.len() + self.out.len()
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    fn take_back_overdue(&mut self, now: Instant) {
        let overdue: Vec<Out> = self
            .out
            .extract_if(.., |_, out| out.until <= now)
            .map(|(_, out)| out)
            .collect();
        for out in overdue {
            let since = out.until;
            self.give_back(out, since);
        }
    }

    fn give_back(&mut self, out: Out, failed_at: Instant) {
        if out.tries >= self.settings.max_tries {
            self.dead.push(out.job);
            return;
        }
        let factor = 2_u32.saturating_pow(out.tries - 1);
        self.waiting.push_back(Waiting {
            job: out.job,
            tries: out.tries,
            not_before: Some(failed_at + self.settings.first_pause.saturating_mul(factor)),
        });
    }
}
