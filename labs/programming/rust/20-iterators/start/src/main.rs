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
    let mut sum = 0;
    for i in 0..cups.len() {
        if cups[i].drink == "latte" {
            sum += cups[i].seconds;
        }
    }
    sum
}

fn main() {
    let text = std::fs::read_to_string("cups.txt").expect("cups.txt is part of the lab");
    let cups = parse(&text).expect("the file of the lab has no faults");
    println!("{}", total(&cups));
    // println!("{}", slow(&cups));
    // println!("{:?}", first_after(&cups, 11));
    // println!("{:?}", first_after(&cups, 16));
    // println!("{:?}", by_hour(&cups));
    // println!("{:?}", longest_pause(&cups));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn nothing_from_nothing() {
        assert_eq!(total(&[]), 0);
    }

    // #[test]
    // fn pairs_of_three() {
    //     let pairs: Vec<_> = Pairs::new([1, 2, 3].into_iter()).collect();
    //     assert_eq!(pairs, [(1, 2), (2, 3)]);
    // }

    // #[test]
    // fn no_pairs_without_two() {
    //     assert_eq!(Pairs::new([1].into_iter()).count(), 0);
    //     assert_eq!(Pairs::new(std::iter::empty::<u8>()).count(), 0);
    // }
}
