use crate::disk::Disk;

/// Writes down orders. To save time, it syncs only after every fourth one.
pub struct Notebook<D: Disk> {
    pub disk: D,
    unsynced: Vec<u32>,
    /// true: says "written down" at once. That is the mistake.
    pub hasty: bool,
}

impl<D: Disk> Notebook<D> {
    pub fn new(disk: D, hasty: bool) -> Self {
        Notebook { disk, unsynced: Vec::new(), hasty }
    }

    /// Returns the orders that are certain from now on. Only these guests get their receipt.
    pub fn write(&mut self, order: u32) -> Vec<u32> {
        self.disk.append(&format!("{order}\n"));
        self.unsynced.push(order);
        if self.unsynced.len() == 4 {
            self.disk.sync();
            let certain = std::mem::take(&mut self.unsynced);
            return if self.hasty { vec![order] } else { certain };
        }
        if self.hasty { vec![order] } else { Vec::new() }
    }
}
