//! A server for 1,000 requests per second gets 900. For two seconds, it is ten times slower.
//! What happens afterwards? 60 seconds of simulated time, in a few seconds of real time.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use storm::budget::Budget;
use tokio::sync::{Semaphore, oneshot};
use tokio::time::{Instant, sleep, sleep_until, timeout};

const PATIENCE: Duration = Duration::from_millis(200);

#[derive(Clone, Copy)]
struct Plan {
    name: &'static str,
    /// The server does not begin with requests that have already waited for too long.
    drops_old: bool,
    budget: bool,
    attempts: u32,
}

struct World {
    plan: Plan,
    start: Instant,
    hands: Semaphore,
    budget: Mutex<Budget>,
    /// Answers in time, for each 10 seconds.
    good: [AtomicU32; 6],
    /// What the server has worked on.
    worked: AtomicU32,
}

impl World {
    fn second(&self) -> usize {
        self.start.elapsed().as_secs() as usize
    }

    /// One request inside the server. It does not notice if the guest has gone.
    async fn serve(self: Arc<Self>, sent: Instant, answer: oneshot::Sender<()>) {
        let _hand = self.hands.acquire().await.unwrap();
        if self.plan.drops_old && sent.elapsed() > PATIENCE / 2 {
            return;
        }
        self.worked.fetch_add(1, Relaxed);
        let slow = (10..12).contains(&self.second());
        sleep(Duration::from_millis(if slow { 100 } else { 10 })).await;
        let _ = answer.send(());
    }

    /// One guest: one or more attempts, with 200 ms patience each.
    async fn guest(self: Arc<Self>) {
        let came = self.second() / 10;
        self.budget.lock().unwrap().first_attempt();
        for attempt in 0..self.plan.attempts {
            if attempt > 0 && self.plan.budget && !self.budget.lock().unwrap().may_repeat() {
                return;
            }
            let (answer, answered) = oneshot::channel();
            tokio::spawn(self.clone().serve(Instant::now(), answer));
            if let Ok(Ok(())) = timeout(PATIENCE, answered).await {
                self.good[came].fetch_add(1, Relaxed);
                return;
            }
        }
    }
}

async fn run(plan: Plan) {
    let world = Arc::new(World {
        plan,
        start: Instant::now(),
        hands: Semaphore::new(10),
        budget: Mutex::default(),
        good: Default::default(),
        worked: AtomicU32::new(0),
    });
    let mut rng = StdRng::seed_from_u64(1);
    let mut next = world.start;
    while world.start.elapsed() < Duration::from_secs(60) {
        tokio::spawn(world.clone().guest());
        // On average 1.11 ms, so 900 per second, but irregularly, as in life.
        next += Duration::from_secs_f64(-(1.0 - rng.random::<f64>()).ln() / 900.0);
        sleep_until(next).await;
    }
    let good: Vec<String> =
        world.good.iter().map(|g| format!("{:>4} %", g.load(Relaxed) * 100 / 9000)).collect();
    println!("{:<34} {}   work: {:>6}", plan.name, good.join(" "), world.worked.load(Relaxed));
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    println!("{:<34}   0-10  10-20  20-30  30-40  40-50  50-60", "served in time, second");
    for (name, drops_old, budget, attempts) in [
        ("up to 4 attempts", false, false, 4),
        ("4 attempts, with a budget", false, true, 4),
        ("only one attempt", false, false, 1),
        ("4 attempts, server drops old ones", true, false, 4),
        ("budget, and dropping", true, true, 4),
    ] {
        run(Plan { name, drops_old, budget, attempts }).await;
    }
}
