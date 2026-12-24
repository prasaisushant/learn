//! Adds up all requests, and writes the report.

use crate::entry::Entry;
use crate::histogram::Histogram;
use crate::top::Top;
use std::io::{self, BufRead, Read, Write};

/// So many different texts are kept for each list.
const ROOM: usize = 10_000;
/// A longer line is not a log line.
const LONGEST_LINE: u64 = 64 * 1024;

#[derive(Debug)]
pub struct Summary {
    requests: u64,
    unreadable: u64,
    /// By first digit: `classes[5]` are the errors of the server.
    classes: [u64; 6],
    hours: [Hour; 24],
    durations: Histogram,
    paths: Top,
    failing: Top,
}

#[derive(Debug, Default, Clone, Copy)]
struct Hour {
    requests: u64,
    errors: u64,
}

impl Default for Summary {
    fn default() -> Self {
        Self {
            requests: 0,
            unreadable: 0,
            classes: [0; 6],
            hours: [Hour::default(); 24],
            durations: Histogram::default(),
            paths: Top::new(ROOM),
            failing: Top::new(ROOM),
        }
    }
}

impl Summary {
    pub fn add(&mut self, entry: &Entry) {
        self.requests += 1;
        if let Some(class) = self.classes.get_mut(usize::from(entry.status / 100)) {
            *class += 1;
        }
        let hour = &mut self.hours[usize::from(entry.hour)];
        hour.requests += 1;
        self.durations.add(entry.micros);
        self.paths.add(entry.path);
        if entry.status >= 500 {
            hour.errors += 1;
            self.failing
                .add(&format!("{} {}", entry.address, entry.path));
        }
    }

    /// Reads line by line, always into the same buffer.
    pub fn read(&mut self, mut input: impl BufRead) -> io::Result<()> {
        let mut line = Vec::new();
        loop {
            line.clear();
            let length = (&mut input)
                .take(LONGEST_LINE)
                .read_until(b'\n', &mut line)?;
            if length == 0 {
                return Ok(());
            }
            if line.last() != Some(&b'\n') && length as u64 == LONGEST_LINE {
                input.skip_until(b'\n')?;
                self.unreadable += 1;
                continue;
            }
            match std::str::from_utf8(&line).ok().and_then(Entry::parse) {
                Some(entry) => self.add(&entry),
                None => self.unreadable += 1,
            }
        }
    }

    pub fn write(&self, out: &mut impl Write, top: usize) -> io::Result<()> {
        writeln!(out, "requests    {:>12}", self.requests)?;
        writeln!(out, "unreadable  {:>12}", self.unreadable)?;
        for (class, count) in self.classes.iter().enumerate().skip(2) {
            writeln!(out, "status {class}xx  {count:>12}")?;
        }
        for percent in [50.0, 95.0, 99.0, 99.9] {
            if let Some(micros) = self.durations.percentile(percent) {
                let name = format!("p{percent}");
                writeln!(out, "{name:<11} {:>9.1} ms", micros as f64 / 1000.0)?;
            }
        }

        writeln!(out, "\nhour    requests    errors")?;
        for (number, hour) in self.hours.iter().enumerate() {
            if hour.requests > 0 {
                writeln!(out, "{number:>4} {:>11} {:>9}", hour.requests, hour.errors)?;
            }
        }
        self.list(out, "most wanted", &self.paths, top)?;
        self.list(out, "most server errors", &self.failing, top)
    }

    fn list(&self, out: &mut impl Write, title: &str, list: &Top, top: usize) -> io::Result<()> {
        writeln!(out, "\n{title}")?;
        for (text, count) in list.first(top) {
            writeln!(out, "{count:>12}  {text}")?;
        }
        if list.missing() > 0 {
            writeln!(out, "              (each up to {} more)", list.missing())?;
        }
        Ok(())
    }
}
