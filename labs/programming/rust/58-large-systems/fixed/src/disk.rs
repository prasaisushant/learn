use rand::{RngExt, SeedableRng, rngs::StdRng};

/// What our notebook needs of a disk. The real one is a file, the one for tests is below.
pub trait Disk {
    fn append(&mut self, line: &str);
    fn sync(&mut self);
}

/// A disk that behaves as badly as real ones may: what was not synced can get lost in a power cut.
pub struct SimDisk {
    safe: String,
    in_the_air: String,
    rng: StdRng,
}

impl SimDisk {
    pub fn new(seed: u64) -> Self {
        SimDisk { safe: String::new(), in_the_air: String::new(), rng: StdRng::seed_from_u64(seed) }
    }

    /// Any part of the unsynced text survives, from the front: nothing, half a line, or all.
    pub fn power_cut(&mut self) {
        let keep = self.rng.random_range(0..=self.in_the_air.len());
        self.safe.push_str(&self.in_the_air[..keep]);
        self.in_the_air.clear();
    }

    pub fn contents(&self) -> &str {
        &self.safe
    }
}

impl Disk for SimDisk {
    fn append(&mut self, line: &str) {
        self.in_the_air.push_str(line);
    }

    fn sync(&mut self) {
        self.safe.push_str(&self.in_the_air);
        self.in_the_air.clear();
    }
}
