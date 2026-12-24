//! Counts how often which duration appears, with a fixed amount of memory.

/// Each doubling of the value is cut into 16 equal boxes.
const PARTS: u64 = 16;
const BOXES: usize = 61 * PARTS as usize;

#[derive(Debug, Clone, PartialEq)]
pub struct Histogram {
    boxes: Vec<u64>,
    count: u64,
}

impl Default for Histogram {
    fn default() -> Self {
        Self {
            boxes: vec![0; BOXES],
            count: 0,
        }
    }
}

/// The box of a value. Up to 31, each value has its own box.
fn index(value: u64) -> usize {
    if value < PARTS {
        return value as usize;
    }
    let shift = value.ilog2() - PARTS.ilog2();
    let part = value >> shift; // from 16 to 31
    (u64::from(shift) * PARTS + part) as usize
}

/// The largest value that belongs into this box.
fn upper(index: usize) -> u64 {
    let index = index as u64;
    if index < 2 * PARTS {
        return index;
    }
    let shift = index / PARTS - 1;
    let part = index % PARTS + PARTS;
    (part << shift) + ((1 << shift) - 1)
}

impl Histogram {
    pub fn add(&mut self, value: u64) {
        self.boxes[index(value)] += 1;
        self.count += 1;
    }

    /// The value that `percent` of all values do not exceed. At most 6.25 % too high.
    pub fn percentile(&self, percent: f64) -> Option<u64> {
        let wanted = (self.count as f64 * percent / 100.0).ceil().max(1.0) as u64;
        let mut seen = 0;
        self.boxes.iter().enumerate().find_map(|(i, n)| {
            seen += n;
            (seen >= wanted).then(|| upper(i))
        })
    }

    pub fn merge(&mut self, other: &Self) {
        for (mine, theirs) in self.boxes.iter_mut().zip(&other.boxes) {
            *mine += theirs;
        }
        self.count += other.count;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    #[test]
    fn small_and_empty() {
        let mut histogram = Histogram::default();
        assert_eq!(histogram.percentile(50.0), None);
        for value in 1..=10 {
            histogram.add(value);
        }
        assert_eq!(histogram.percentile(50.0), Some(5));
        assert_eq!(histogram.percentile(99.0), Some(10));
        histogram.add(u64::MAX);
        assert_eq!(histogram.percentile(100.0), Some(u64::MAX));
    }

    proptest! {
        #[test]
        fn close_to_the_exact_answer(
            mut values in prop::collection::vec(0u64..100_000_000, 1..300),
            percent in 1.0f64..100.0,
        ) {
            let mut histogram = Histogram::default();
            values.iter().for_each(|v| histogram.add(*v));
            values.sort();
            let place = (values.len() as f64 * percent / 100.0).ceil() as usize;
            let exact = values[place - 1];
            let found = histogram.percentile(percent).expect("not empty");
            prop_assert!(found >= exact, "{found} < {exact}");
            prop_assert!(found - exact <= exact / 16, "{found} is far from {exact}");
        }
    }
}
