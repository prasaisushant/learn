//! The quick version. It must give exactly the same result as `slow.rs`.

use crate::Top;
use std::collections::HashMap;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::thread;

pub fn top_customers(text: &str, count: usize) -> Vec<Top> {
    top_with_threads(text, count, 4)
}

pub fn top_with_threads(text: &str, count: usize, threads: usize) -> Vec<Top> {
    let pieces = cut(text, threads.max(1));
    let parts: Vec<_> = thread::scope(|scope| {
        let workers: Vec<_> = pieces
            .into_iter()
            .map(|piece| scope.spawn(move || sum_up(piece)))
            .collect();
        workers
            .into_iter()
            .map(|worker| worker.join().expect("a worker has crashed"))
            .collect()
    });
    let mut parts = parts.into_iter();
    let mut sums = parts.next().unwrap_or_default();
    for part in parts {
        for (name, cents) in part {
            *sums.entry(name).or_default() += cents;
        }
    }
    let mut list: Vec<(&str, u64)> = sums.into_iter().collect();
    list.sort_unstable_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    list.truncate(count);
    list.into_iter()
        .map(|(name, cents)| Top {
            name: name.to_string(),
            cents,
        })
        .collect()
}

/// Cuts the text into pieces of about the same size, always after the end of a line.
pub fn cut(text: &str, pieces: usize) -> Vec<&str> {
    let mut result = Vec::with_capacity(pieces);
    let mut rest = text;
    for left in (1..=pieces).rev() {
        let guess = rest.len() / left;
        let end = rest.as_bytes()[guess..]
            .iter()
            .position(|&b| b == b'\n')
            .map_or(rest.len(), |p| guess + p + 1);
        let (piece, other) = rest.split_at(end);
        result.push(piece);
        rest = other;
    }
    result
}

/// A small number for a name. Comparing numbers is quicker than comparing texts.
fn short_hash(name: &str) -> u16 {
    let mut hasher = DefaultHasher::new();
    name.hash(&mut hasher);
    hasher.finish() as u16
}

/// One shelf for each short hash. In a shelf lie the names that have this hash.
fn sum_up(piece: &str) -> HashMap<&str, u64> {
    let mut shelves: Vec<Vec<(&str, u64)>> = vec![Vec::new(); 65_536];
    for line in piece.lines() {
        let Some((name, cents)) = parse(line) else {
            continue;
        };
        let shelf = &mut shelves[usize::from(short_hash(name))];
        match shelf.iter_mut().find(|(other, _)| *other == name) {
            Some((_, sum)) => *sum += cents,
            None => shelf.push((name, cents)),
        }
    }
    shelves.into_iter().flatten().collect()
}

/// `DATE;NAME;CENTS`. Damaged lines give `None`.
fn parse(line: &str) -> Option<(&str, u64)> {
    let (_date, rest) = line.split_once(';')?;
    let (name, cents) = rest.split_once(';')?;
    Some((name, cents.parse().ok()?))
}
