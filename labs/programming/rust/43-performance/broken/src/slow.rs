//! Slow, but correct. Do not change it: it is the judge.

use crate::Top;

pub fn top_customers(text: &str, count: usize) -> Vec<Top> {
    let lines: Vec<String> = text.lines().map(String::from).collect();
    let mut sums: Vec<Top> = Vec::new();
    for line in lines.clone() {
        let parts: Vec<String> = line.splitn(3, ';').map(String::from).collect();
        if parts.len() != 3 {
            continue;
        }
        let Ok(cents) = parts[2].parse::<u64>() else {
            continue;
        };
        let name = parts[1].clone();
        if let Some(old) = sums.iter_mut().find(|top| top.name == name) {
            old.cents += cents;
        } else {
            sums.push(Top { name, cents });
        }
    }
    sums.sort_by(|a, b| b.cents.cmp(&a.cents).then(a.name.cmp(&b.name)));
    sums.into_iter().take(count).collect()
}
