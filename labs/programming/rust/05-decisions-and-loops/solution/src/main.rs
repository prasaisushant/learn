const STEPS: [u8; 8] = [1, 4, 9, 4, 2, 5, 0, 3];

fn main() {
    for (i, state) in STEPS.iter().enumerate() {
        match *state {
            9 => continue,
            0 => break,
            state => println!("step {}: {state} {}", i + 1, state_name(state)),
        }
    }

    let mut degrees = 20;
    while degrees < 80 {
        degrees += 15;
        println!("drying: {degrees}");
    }

    for nozzle in 1..=3 {
        println!("nozzle {nozzle} clean");
    }
}

fn state_name(state: u8) -> &'static str {
    match state {
        0 => "off",
        1 => "heating",
        2 => "ready",
        3 => "brewing",
        4 => "cleaning",
        5 | 6 => "empty",
        _ => "unknown",
    }
}
