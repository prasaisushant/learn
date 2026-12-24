//! A web service with 100 places. 400 orders per second need 5 ms each.
//! 40 receipts per second need the printer, 20 ms each. From second 10 to 20, the printer does not answer.
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use storm::breaker::Breaker;
use tokio::sync::Semaphore;
use tokio::time::{Instant, interval, sleep, timeout};

#[derive(Clone, Copy)]
struct Plan {
    name: &'static str,
    /// How long we wait for the printer.
    limit: Duration,
    /// So many of the 100 places may wait for the printer at the same time.
    printer_places: usize,
    breaker: bool,
}

struct Service {
    plan: Plan,
    start: Instant,
    places: Semaphore,
    printer_places: Semaphore,
    breaker: Mutex<Breaker>,
    /// Per 5 seconds: orders that were taken.
    orders: [AtomicU32; 6],
    receipts: AtomicU32,
    /// How often somebody has waited for the broken printer in vain.
    in_vain: AtomicU32,
}

impl Service {
    fn second(&self) -> usize {
        self.start.elapsed().as_secs() as usize
    }

    async fn printer(&self) {
        if (10..20).contains(&self.second()) {
            sleep(Duration::from_secs(60)).await; // no answer, and no error either
        }
        sleep(Duration::from_millis(20)).await;
    }

    async fn order(self: Arc<Self>) {
        let came = self.second() / 5;
        let Ok(_place) = self.places.try_acquire() else { return };
        sleep(Duration::from_millis(5)).await;
        self.orders[came].fetch_add(1, Relaxed);
    }

    async fn receipt(self: Arc<Self>) {
        let Ok(_place) = self.places.try_acquire() else { return };
        let Ok(_printer_place) = self.printer_places.try_acquire() else { return };
        if self.plan.breaker && !self.breaker.lock().unwrap().allows(Instant::now().into_std()) {
            return;
        }
        let ok = timeout(self.plan.limit, self.printer()).await.is_ok();
        self.breaker.lock().unwrap().report(Instant::now().into_std(), ok);
        if ok { &self.receipts } else { &self.in_vain }.fetch_add(1, Relaxed);
    }
}

async fn run(plan: Plan) {
    let service = Arc::new(Service {
        plan,
        start: Instant::now(),
        places: Semaphore::new(100),
        printer_places: Semaphore::new(plan.printer_places),
        breaker: Mutex::default(),
        orders: Default::default(),
        receipts: AtomicU32::new(0),
        in_vain: AtomicU32::new(0),
    });
    let mut tick = interval(Duration::from_millis(25)); // 40 times per second
    for _ in 0..30 * 40 {
        tick.tick().await;
        tokio::spawn(service.clone().receipt());
        for _ in 0..10 {
            tokio::spawn(service.clone().order());
        }
    }
    sleep(Duration::from_secs(1)).await;
    let orders: Vec<String> =
        service.orders.iter().map(|n| format!("{:>3} %", (n.load(Relaxed) * 100 / 2000).min(100))).collect();
    let (receipts, in_vain) = (service.receipts.load(Relaxed), service.in_vain.load(Relaxed));
    println!("{:<30} {}   receipts: {receipts:>4}, in vain: {in_vain}", plan.name, orders.join("  "));
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    println!("{:<30}   0-5  5-10  10-15  15-20  20-25  25-30", "orders taken, second");
    let (long, short) = (Duration::from_secs(30), Duration::from_secs(1));
    for (name, limit, printer_places, breaker) in [
        ("30 s time limit", long, 100, false),
        ("places for the printer: 10", long, 10, false),
        ("1 s time limit", short, 100, false),
        ("places, 1 s, and a fuse", short, 10, true),
    ] {
        run(Plan { name, limit, printer_places, breaker }).await;
    }
}
