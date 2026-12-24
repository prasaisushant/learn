struct Bar {
    name: String,
    served: u32,
}

impl Bar {
    fn name(&self) -> &str {
        &self.name
    }

    fn serve(&mut self) -> String {
        let name = self.name();
        self.served += 1;
        format!("{name}: {}", self.served)
    }
}

pub fn run() -> String {
    let mut bar = Bar {
        name: "station".to_string(),
        served: 7,
    };
    bar.serve()
}
