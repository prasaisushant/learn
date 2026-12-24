struct Minutes(u64);
struct Seconds(u64);

#[derive(Debug)]
struct Timer {
    left: u64,
}

impl Timer {
    fn new(minutes: Minutes, seconds: Seconds) -> Self {
        Self {
            left: minutes.0 * 60 + seconds.0,
        }
    }

    fn tick(&mut self) {
        self.left = self.left.saturating_sub(30);
    }

    fn is_over(&self) -> bool {
        self.left == 0
    }
}

fn main() {
    // The washing takes 5 minutes and 30 seconds.
    let mut timer = Timer::new(Minutes(5), Seconds(30));
    println!("starting with {} seconds", timer.left);

    let mut rounds = 0;
    while !timer.is_over() {
        timer.tick();
        rounds += 1;
        if rounds > 1000 {
            println!("emergency stop");
            break;
        }
    }
    println!("{rounds} rounds");
}
