//! Decides when an address counts as down. Pure logic, without network and clock.

/// After so many failures in a row, an address counts as down.
pub const FAILURES: u32 = 3;
/// After so many successes in a row, it counts as up again.
pub const SUCCESSES: u32 = 2;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Health {
    Unknown,
    Up,
    Down,
}

#[derive(Debug, Clone, PartialEq)]
pub struct State {
    pub health: Health,
    /// How many results in a row have spoken against `health`.
    against: u32,
}

impl Default for State {
    fn default() -> Self {
        Self {
            health: Health::Unknown,
            against: 0,
        }
    }
}

impl State {
    /// Takes in a result. Gives the new health if it has changed.
    pub fn add(&mut self, ok: bool) -> Option<Health> {
        let (seen, needed) = if ok {
            (Health::Up, SUCCESSES)
        } else {
            (Health::Down, FAILURES)
        };
        if seen == self.health {
            self.against = 0;
            return None;
        }
        self.against += 1;
        // At the beginning, one single success is enough.
        let first = self.health == Health::Unknown && ok;
        if self.against >= needed || first {
            *self = Self {
                health: seen,
                against: 0,
            };
            return Some(seen);
        }
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// `+` is a good result, `-` a bad one. Gives all changes.
    fn play(results: &str) -> Vec<Health> {
        let mut state = State::default();
        results
            .chars()
            .filter_map(|c| state.add(c == '+'))
            .collect()
    }

    #[test]
    fn one_failure_is_no_alarm() {
        assert_eq!(play("+--+-+--+"), [Health::Up]);
    }

    #[test]
    fn three_in_a_row_are_an_alarm() {
        assert_eq!(play("+---"), [Health::Up, Health::Down]);
        assert_eq!(play("---"), [Health::Down]);
        assert_eq!(
            play("+-------"),
            [Health::Up, Health::Down],
            "only one message"
        );
    }

    #[test]
    fn comes_back_after_two() {
        assert_eq!(play("---+-+-"), [Health::Down]);
        assert_eq!(play("---+-++"), [Health::Down, Health::Up]);
    }
}
