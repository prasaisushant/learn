use std::collections::BTreeMap;

#[derive(Debug, PartialEq)]
struct Cup {
    hour: u32,
    drink: String,
    seconds: u32,
}

fn parse(text: &str) -> Option<Vec<Cup>> {
    text.lines()
        .map(|line| {
            let mut words = line.split(' ');
            Some(Cup {
                hour: words.next()?.parse().ok()?,
                drink: words.next()?.to_string(),
                seconds: words.next()?.parse().ok()?,
            })
        })
        .collect()
}

fn total(cups: &[Cup]) -> u32 {
    cups.iter()
        .filter(|cup| cup.drink == "latte")
        .map(|cup| cup.seconds)
        .sum()
}

fn slow(cups: &[Cup]) -> String {
    cups.iter()
        .filter(|cup| cup.seconds > 30)
        .map(|cup| cup.drink.to_uppercase())
        .collect::<Vec<_>>()
        .join(", ")
}

fn first_after(cups: &[Cup], hour: u32) -> Option<&Cup> {
    cups.iter().find(|cup| cup.hour > hour)
}

fn by_hour(cups: &[Cup]) -> BTreeMap<u32, usize> {
    cups.iter().fold(BTreeMap::new(), |mut hours, cup| {
        *hours.entry(cup.hour).or_insert(0) += 1;
        hours
    })
}

/// Gives each element together with the one behind it.
struct Pairs<I: Iterator> {
    items: I,
    last: Option<I::Item>,
}

impl<I: Iterator> Pairs<I> {
    fn new(mut items: I) -> Self {
        let last = items.next();
        Self { items, last }
    }
}

impl<I> Iterator for Pairs<I>
where
    I: Iterator,
    I::Item: Clone,
{
    type Item = (I::Item, I::Item);

    fn next(&mut self) -> Option<Self::Item> {
        let now = self.items.next()?;
        let before = self.last.replace(now.clone())?;
        Some((before, now))
    }
}

fn longest_pause(cups: &[Cup]) -> Option<u32> {
    Pairs::new(cups.iter()).map(|(a, b)| b.hour - a.hour).max()
}

fn main() {
    let text = std::fs::read_to_string("cups.txt").expect("cups.txt is part of the lab");
    let cups = parse(&text).expect("the file of the lab has no faults");
    println!("{}", total(&cups));
    println!("{}", slow(&cups));
    println!("{:?}", first_after(&cups, 11));
    println!("{:?}", first_after(&cups, 16));
    println!("{:?}", by_hour(&cups));
    println!("{:?}", longest_pause(&cups));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pairs_of_three() {
        let pairs: Vec<_> = Pairs::new([1, 2, 3].into_iter()).collect();
        assert_eq!(pairs, [(1, 2), (2, 3)]);
    }

    #[test]
    fn no_pairs_without_two() {
        assert_eq!(Pairs::new([1].into_iter()).count(), 0);
        assert_eq!(Pairs::new(std::iter::empty::<u8>()).count(), 0);
    }

    #[test]
    fn nothing_from_nothing() {
        assert_eq!(total(&[]), 0);
        assert_eq!(longest_pause(&[]), None);
    }
}
