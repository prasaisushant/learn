// Story: `name()` borrows the whole bar while `served` changes.
// Owner: the bar.
// Repair: change first, look afterwards.
struct Bar {
    name: String,
    served: u32,
}

impl Bar {
    fn name(&self) -> &str {
        &self.name
    }

    fn serve(&mut self) -> String {
        self.served += 1;
        format!("{}: {}", self.name(), self.served)
    }
}

pub fn run() -> String {
    let mut bar = Bar {
        name: "station".to_string(),
        served: 7,
    };
    bar.serve()
}
