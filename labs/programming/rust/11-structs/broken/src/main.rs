#[derive(Debug, Clone, Copy)]
struct Timer {
    left: u64,
}

impl Timer {
    fn new(seconds: u64, minutes: u64) -> Self {
        Self {
            left: minutes * 60 + seconds,
        }
    }

    fn tick(mut self) {
        self.left = self.left.saturating_sub(30);
    }

    fn is_over(&self) -> bool {
        self.left == 0
    }
}

fn main() {
    // The washing takes 5 minutes and 30 seconds.
    let timer = Timer::new(5, 30);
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
