use starts::{Watcher, text};
use std::time::Duration;

fn main() -> anyhow::Result<()> {
    let mut watcher = Watcher::new()?;
    println!("watching, end with Ctrl+C");
    loop {
        for start in watcher.new_starts()? {
            println!("{:>8}  {}", start.pid, text(&start.name));
        }
        std::thread::sleep(Duration::from_millis(100));
    }
}
