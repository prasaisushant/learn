mod card {
    use std::fmt;

    /// Always true: `stamps` is smaller than 10.
    #[derive(Debug)]
    pub struct Card {
        owner: String,
        stamps: u32,
        free: u32,
    }

    impl Card {
        const FULL: u32 = 10;

        pub fn new(owner: &str) -> Self {
            Self {
                owner: owner.to_string(),
                stamps: 0,
                free: 0,
            }
        }

        /// The only place that changes the stamps, so the rule is kept here.
        pub fn buy(&mut self, cups: u32) {
            let all = self.stamps + cups;
            self.free += all / Self::FULL;
            self.stamps = all % Self::FULL;
        }

        pub fn redeem(&mut self) -> bool {
            if self.free == 0 {
                return false;
            }
            self.free -= 1;
            true
        }

        /// Takes the other card away, so it cannot be used twice.
        pub fn merge(&mut self, other: Card) {
            self.free += other.free;
            self.buy(other.stamps);
        }

        pub fn stamps(&self) -> u32 {
            self.stamps
        }

        pub fn free(&self) -> u32 {
            self.free
        }
    }

    impl fmt::Display for Card {
        fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
            write!(
                f,
                "{}: {} stamps, {} free",
                self.owner, self.stamps, self.free
            )
        }
    }
}

fn main() {
    let mut ada = card::Card::new("Ada");
    ada.buy(4);
    println!("{ada}");
    ada.buy(19);
    println!("{ada}");
    println!("{} {} {}", ada.redeem(), ada.redeem(), ada.redeem());
    println!("{ada}");

    let mut old = card::Card::new("Ada, old card");
    old.buy(18);
    ada.merge(old);
    println!("{ada}");
    println!("{} {}", ada.stamps(), ada.free());
}
