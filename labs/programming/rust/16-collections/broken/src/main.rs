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
    let mut names: Vec<&String> = Vec::new();
    let mut counts: HashMap<&String, usize> = HashMap::new();
    for name in &visits {
        if !names.contains(&name) {
            names.push(name);
        }
        let count = visits.iter().filter(|v| *v == name).count();
        counts.insert(name, count);
    }
    let mut list: Vec<(&String, usize)> = counts.into_iter().collect();
    list.sort_by(|a, b| b.1.cmp(&a.1));
    println!("{} guests", names.len());
    for (name, count) in list.iter().take(8) {
        println!("{name} {count}");
    }
}
