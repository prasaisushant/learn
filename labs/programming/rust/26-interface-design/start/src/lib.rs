//! Controls the heating of the café.

#[derive(Default)]
pub struct Heating {
    pub online: bool,
    pub log: Vec<String>,
}

impl Heating {
    pub fn connect(&mut self) {
        self.online = true;
    }

    pub fn set(&mut self, room: u32, degrees: u32, eco: bool, locked: bool) {
        if self.online {
            self.log.push(format!(
                "room {room}: {degrees} degrees, eco {eco}, locked {locked}"
            ));
        }
    }
}
