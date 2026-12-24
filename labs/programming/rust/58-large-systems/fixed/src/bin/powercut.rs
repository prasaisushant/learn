//! 1,000 lives of a notebook. Each one ends with a power cut at a random moment.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use storm::{disk::SimDisk, notebook::Notebook};

/// Everything that chance decides comes from this one number.
fn one_life(seed: u64, hasty: bool) -> Result<(), String> {
    let mut rng = StdRng::seed_from_u64(seed);
    let mut book = Notebook::new(SimDisk::new(rng.random()), hasty);
    let mut promised = Vec::new();
    for order in 1..=rng.random_range(1..20) {
        promised.extend(book.write(order));
    }
    book.disk.power_cut();
    let text = book.disk.contents();
    // A last line without its end is a half one, and does not count.
    let whole: Vec<&str> = text.split_inclusive('\n').filter(|l| l.ends_with('\n')).map(str::trim).collect();
    match promised.iter().find(|p| !whole.contains(&p.to_string().as_str())) {
        Some(lost) => Err(format!("seed {seed}: order {lost} was promised, and is gone")),
        None => Ok(()),
    }
}

fn main() {
    for hasty in [true, false] {
        let lost: Vec<u64> = (0..1000).filter(|&seed| one_life(seed, hasty).is_err()).collect();
        println!("hasty = {hasty}: {} of 1000 lives with a loss", lost.len());
        if let Some(&seed) = lost.first() {
            println!("  {:?}", one_life(seed, hasty));
            println!("  {:?}", one_life(seed, hasty));
        }
    }
}
