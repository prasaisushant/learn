#![deny(unreachable_patterns)]

#[derive(Debug, Clone, Copy, PartialEq)]
enum Door {
    Open,
    Closed,
    Locked,
    Alarm,
}

#[derive(Debug, Clone, Copy)]
enum Event {
    Push,
    Close,
    TurnKey,
    Forced,
}

fn show(door: Door) -> &'static str {
    match door {
        Door::Alarm => "ALARM",
        Door::Locked => "locked",
        Door::Closed => "closed",
        Door::Open => "open",
    }
}

fn next(door: Door, event: Event) -> Door {
    match (door, event) {
        (Door::Closed, Event::Push) => Door::Open,
        (Door::Open, Event::Close) => Door::Closed,
        (Door::Closed, Event::TurnKey) => Door::Locked,
        (Door::Locked, Event::TurnKey) => Door::Closed,
        (Door::Locked, Event::Push) => Door::Locked,
        (_, Event::Forced) => Door::Alarm,
        // A door in alarm stays so until somebody turns the key.
        (Door::Alarm, Event::TurnKey) => Door::Locked,
        (Door::Alarm, Event::Push | Event::Close) => door,
        (Door::Open, Event::Push | Event::TurnKey) => door,
        (Door::Closed | Door::Locked, Event::Close) => door,
    }
}

fn main() {
    let mut door = Door::Closed;
    println!("{}", show(door));
    for event in [
        Event::Push,
        Event::Close,
        Event::TurnKey,
        Event::Push,
        Event::Forced,
        Event::Push,
    ] {
        door = next(door, event);
        println!("{event:?}: {}", show(door));
    }
}
