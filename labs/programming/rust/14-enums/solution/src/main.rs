#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Light {
    Red,
    RedYellow,
    Green { seconds: u32 },
    Yellow,
}

#[derive(Debug, Clone, Copy)]
enum Event {
    VanWaiting,
    Tick,
}

const GREEN: Light = Light::Green { seconds: 3 };

impl Light {
    fn next(self, event: Event) -> Light {
        match (self, event) {
            (Light::Red, Event::VanWaiting) => Light::RedYellow,
            (Light::RedYellow, Event::Tick) => GREEN,
            (Light::Green { seconds: 0 | 1 }, Event::Tick) => Light::Yellow,
            (Light::Green { seconds }, Event::Tick) => Light::Green {
                seconds: seconds - 1,
            },
            (Light::Green { .. }, Event::VanWaiting) => GREEN,
            (Light::Yellow, Event::Tick) => Light::Red,
            // Written out, so that a new state or event is noticed here.
            (Light::Red, Event::Tick) => self,
            (Light::RedYellow | Light::Yellow, Event::VanWaiting) => self,
        }
    }

    fn may_drive(&self) -> bool {
        matches!(self, Light::Green { .. })
    }
}

fn main() {
    use Event::{Tick, VanWaiting};
    let events = [
        Tick, VanWaiting, Tick, Tick, Tick, VanWaiting, Tick, Tick, Tick, Tick, Tick,
    ];
    let mut light = Light::Red;
    for event in events {
        light = light.next(event);
        println!("{event:?} -> {light:?}, drive: {}", light.may_drive());
    }
}
