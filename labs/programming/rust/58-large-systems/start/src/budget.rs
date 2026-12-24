/// Repeating is allowed, but only for a small part of all requests.
/// Each first attempt puts 0.1 into the purse, each repetition costs 1.
pub struct Budget {
    purse: f64,
}

const SHARE: f64 = 0.1;
const MOST: f64 = 10.0;

impl Default for Budget {
    fn default() -> Self {
        Budget { purse: MOST }
    }
}

impl Budget {
    pub fn first_attempt(&mut self) {
        self.purse = (self.purse + SHARE).min(MOST);
    }

    pub fn may_repeat(&mut self) -> bool {
        todo!("{}", self.purse)
    }
}
