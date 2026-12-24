use std::collections::HashMap;

/// 80,000 visits of 40,000 guests, always the same ones.
fn visits() -> Vec<String> {
    let mut seed: u64 = 42;
    (0..80_000)
        .map(|_| {
            seed = seed
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            format!("guest-{:05}", (seed >> 33) % 40_000)
        })
        .collect()
}

fn main() {
    let visits = visits();
    let mut counts: HashMap<&str, usize> = HashMap::new();
    for name in &visits {
        *counts.entry(name).or_insert(0) += 1;
    }
    let mut list: Vec<(&str, usize)> = counts.into_iter().collect();
    list.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    println!("{} guests", list.len());
    for (name, count) in list.iter().take(8) {
        println!("{name} {count}");
    }
}
