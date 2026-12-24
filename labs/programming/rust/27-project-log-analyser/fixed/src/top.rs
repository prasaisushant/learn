//! Finds the most frequent texts, also when there are more different ones than fit into memory.

use std::collections::HashMap;

/// Keeps at most `room` texts (the method of Misra and Gries).
#[derive(Debug, Clone)]
pub struct Top {
    counts: HashMap<String, u64>,
    room: usize,
    missing: u64,
}

impl Top {
    pub fn new(room: usize) -> Self {
        Self {
            counts: HashMap::new(),
            room: room.max(1),
            missing: 0,
        }
    }

    pub fn add(&mut self, text: &str) {
        if let Some(count) = self.counts.get_mut(text) {
            *count += 1;
        } else if self.counts.len() < self.room {
            self.counts.insert(text.to_string(), 1);
        } else {
            // No room: everybody pays one. Who has nothing left, goes.
            self.missing += 1;
            self.counts.retain(|_, count| {
                *count -= 1;
                *count > 0
            });
        }
    }

    /// The first `n`, most frequent first. The true number is at most `missing()` higher.
    pub fn first(&self, n: usize) -> Vec<(&str, u64)> {
        let mut all: Vec<_> = self.counts.iter().map(|(t, c)| (t.as_str(), *c)).collect();
        all.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
        all.truncate(n);
        all
    }

    pub fn missing(&self) -> u64 {
        self.missing
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    #[test]
    fn exact_while_there_is_room() {
        let mut top = Top::new(3);
        "b a b c b a".split(' ').for_each(|t| top.add(t));
        assert_eq!(top.first(2), [("b", 3), ("a", 2)]);
        assert_eq!(top.missing(), 0);
    }

    proptest! {
        #[test]
        fn never_too_high_and_never_far_too_low(texts in prop::collection::vec("[a-f]", 0..200)) {
            let mut top = Top::new(3);
            texts.iter().for_each(|t| top.add(t));
            prop_assert!(top.first(9).len() <= 3);
            prop_assert!(top.missing() <= texts.len() as u64 / 4);
            for letter in ["a", "b", "c", "d", "e", "f"] {
                let exact = texts.iter().filter(|t| *t == letter).count() as u64;
                let found = top.first(9).iter().find(|(t, _)| *t == letter).map_or(0, |(_, c)| *c);
                prop_assert!(found <= exact && exact <= found + top.missing());
            }
        }
    }
}
