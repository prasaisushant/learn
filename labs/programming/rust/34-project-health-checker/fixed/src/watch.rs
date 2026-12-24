//! One task per address, and one that collects all news.

use crate::check::check;
use crate::config::Target;
use crate::state::{Health, State};
use std::collections::BTreeMap;
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::{Semaphore, mpsc, watch};
use tokio::time::{MissedTickBehavior, interval, sleep};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;

#[derive(Debug, Clone)]
pub struct Settings {
    /// Time limit for one check.
    pub limit: Duration,
    /// So many checks may run at the same time.
    pub at_once: usize,
}

/// A change that is worth a message.
#[derive(Debug, Clone, PartialEq)]
pub struct Event {
    pub name: String,
    pub health: Health,
    pub reason: String,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Entry {
    pub health: Health,
    pub last: String,
}

/// The newest state of all addresses, for the status page.
pub type Overview = BTreeMap<String, Entry>;

struct Report {
    name: String,
    result: Result<Duration, String>,
}

/// Starts everything. The channel of events ends when the last check has ended.
pub fn start(
    targets: Vec<Target>,
    settings: &Settings,
    stop: &CancellationToken,
    tasks: &TaskTracker,
) -> (mpsc::Receiver<Event>, watch::Receiver<Overview>) {
    let tickets = Arc::new(Semaphore::new(settings.at_once.max(1)));
    let (reports, incoming) = mpsc::channel(64);
    let count = targets.len() as u32;
    for (n, target) in (0..).zip(targets) {
        // Spread the first checks over the interval, so that not all of them start together.
        let first = target.every * n / count.max(1);
        let work = watch_one(
            target,
            first,
            settings.limit,
            Arc::clone(&tickets),
            reports.clone(),
        );
        let stop = stop.clone();
        tasks.spawn(async move { stop.run_until_cancelled(work).await });
    }
    let (events, news) = mpsc::channel(64);
    let (overview, page) = watch::channel(Overview::new());
    tasks.spawn(collect(incoming, events, overview));
    (news, page)
}

async fn watch_one(
    target: Target,
    first: Duration,
    limit: Duration,
    tickets: Arc<Semaphore>,
    reports: mpsc::Sender<Report>,
) {
    sleep(first).await;
    let mut clock = interval(target.every);
    clock.set_missed_tick_behavior(MissedTickBehavior::Delay);
    loop {
        clock.tick().await;
        let ticket = tickets.acquire().await.expect("never closed");
        let result = check(&target, limit).await;
        drop(ticket);
        let name = target.name.clone();
        if reports.send(Report { name, result }).await.is_err() {
            return;
        }
    }
}

/// Owns all states alone, so there is no lock.
async fn collect(
    mut reports: mpsc::Receiver<Report>,
    events: mpsc::Sender<Event>,
    overview: watch::Sender<Overview>,
) {
    let mut states: BTreeMap<String, State> = BTreeMap::new();
    while let Some(Report { name, result }) = reports.recv().await {
        let state = states.entry(name.clone()).or_default();
        let changed = state.add(result.is_ok());
        let last = match result {
            Ok(took) => format!("{} ms", took.as_millis()),
            Err(problem) => problem,
        };
        let entry = Entry {
            health: state.health,
            last: last.clone(),
        };
        overview.send_modify(|all| {
            all.insert(name.clone(), entry);
        });
        if let Some(health) = changed {
            let event = Event {
                name,
                health,
                reason: last,
            };
            if events.send(event).await.is_err() {
                return;
            }
        }
    }
}
