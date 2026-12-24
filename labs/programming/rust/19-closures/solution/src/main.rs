use std::collections::HashMap;

enum Action<'a> {
    Always(Box<dyn FnMut(u32) + 'a>),
    Once(Option<Box<dyn FnOnce(u32) + 'a>>),
}

struct Bus<'a> {
    actions: HashMap<String, Vec<Action<'a>>>,
}

impl<'a> Bus<'a> {
    fn new() -> Self {
        Self {
            actions: HashMap::new(),
        }
    }

    fn on(&mut self, name: &str, action: impl FnMut(u32) + 'a) {
        self.add(name, Action::Always(Box::new(action)));
    }

    fn once(&mut self, name: &str, action: impl FnOnce(u32) + 'a) {
        self.add(name, Action::Once(Some(Box::new(action))));
    }

    fn add(&mut self, name: &str, action: Action<'a>) {
        self.actions
            .entry(name.to_string())
            .or_default()
            .push(action);
    }

    /// `&mut self`, because the closures may change what they have captured.
    fn emit(&mut self, name: &str, value: u32) -> usize {
        let mut called = 0;
        for action in self.actions.get_mut(name).into_iter().flatten() {
            match action {
                Action::Always(f) => f(value),
                Action::Once(place) => match place.take() {
                    Some(f) => f(value),
                    None => continue,
                },
            }
            called += 1;
        }
        called
    }
}

fn main() {
    let mut sum = 0;
    let mut bus = Bus::new();
    bus.on("sold", |cents| println!("  sold for {cents}"));
    bus.on("sold", |cents| sum += cents);
    let farewell = String::from("good night");
    bus.once("closed", move |hour| {
        let words = farewell;
        println!("  {words}, it is {hour} o'clock");
    });
    for (name, value) in [
        ("sold", 420),
        ("sold", 280),
        ("rain", 1),
        ("closed", 18),
        ("closed", 19),
    ] {
        println!("{name}");
        println!("  {} called", bus.emit(name, value));
    }
    // The bus holds a reference to `sum`. It has to go first.
    drop(bus);
    println!("sum {sum}");
}
