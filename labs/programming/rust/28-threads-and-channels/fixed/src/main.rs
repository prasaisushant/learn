//! The evening report: each branch adds up its own sales.

use std::collections::BTreeMap;
use std::sync::mpsc;
use std::thread;

fn main() {
    let branches = [
        ("airport", vec![120, 80, 340]),
        ("harbour", vec![200, 90]),
        ("market", vec![75, 75, 75, 75]),
    ];

    let (sender, receiver) = mpsc::channel();
    for (name, sales) in branches {
        let sender = sender.clone();
        thread::spawn(move || {
            for sale in sales {
                sender.send((name, sale)).unwrap();
            }
        });
    }

    drop(sender); // The original. Otherwise the loop below waits for ever.

    let mut totals: BTreeMap<&str, u32> = BTreeMap::new();
    for (name, sale) in receiver {
        *totals.entry(name).or_default() += sale;
    }
    for (name, total) in &totals {
        println!("{name}: {total}");
    }
    println!("total: {}", totals.values().sum::<u32>());
}
