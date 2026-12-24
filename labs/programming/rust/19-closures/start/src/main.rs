struct Bus {
    // name -> closures
}

impl Bus {
    fn new() -> Self {
        Self {}
    }
}

fn main() {
    let mut sum = 0;
    let mut bus = Bus::new();
    // Remove the // step by step.
    // bus.on("sold", |cents| println!("  sold for {cents}"));
    // bus.on("sold", |cents| sum += cents);
    // let farewell = String::from("good night");
    // bus.once("closed", move |hour| {
    //     let words = farewell;
    //     println!("  {words}, it is {hour} o'clock");
    // });
    // for (name, value) in [("sold", 420), ("sold", 280), ("rain", 1), ("closed", 18), ("closed", 19)] {
    //     println!("{name}");
    //     println!("  {} called", bus.emit(name, value));
    // }
    println!("sum {sum}");
}
