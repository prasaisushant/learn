struct Cache {
    names: Vec<&'static str>,
}

impl Cache {
    fn add(&mut self, name: &'static str) {
        if !self.names.contains(&name) {
            self.names.push(name);
        }
    }

    fn longest(&self) -> &'static str {
        let mut longest = "";
        for name in &self.names {
            if name.len() > longest.len() {
                longest = name;
            }
        }
        longest
    }
}

fn main() {
    let mut cache = Cache { names: Vec::new() };
    for n in 1..=3 {
        let line = format!("guest {}", "x".repeat(n));
        cache.add(&line);
    }

    let again = String::from("guest x");
    cache.add(&again);
    drop(again);

    println!("{} names, longest: {}", cache.names.len(), cache.longest());
}
