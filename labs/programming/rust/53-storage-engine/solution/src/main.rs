use anyhow::{Context, bail};
use cellar::{Options, Store};
use std::time::Instant;

fn main() -> anyhow::Result<()> {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let words: Vec<&str> = arguments.iter().map(String::as_str).collect();
    let mut store = Store::open(
        words.first().context("usage: cellar FOLDER COMMAND ...")?,
        Options::default(),
    )?;
    match words[1..] {
        ["put", key, value] => store.put(key.as_bytes(), value.as_bytes())?,
        ["get", key] => match store.get(key.as_bytes())? {
            Some(value) => println!("{}", String::from_utf8_lossy(&value)),
            None => bail!("{key} is not there"),
        },
        ["del", key] => store.delete(key.as_bytes())?,
        ["list", from] => {
            for entry in store.from(from.as_bytes()) {
                let (key, value) = entry?;
                println!(
                    "{} = {}",
                    String::from_utf8_lossy(&key),
                    String::from_utf8_lossy(&value)
                );
            }
        }
        // Writes order 1, order 2 ... for ever, and says each number only when it is safe.
        ["rush"] => {
            for number in 1u64.. {
                store.put(format!("order/{number:08}").as_bytes(), b"a coffee")?;
                println!("{number}");
            }
        }
        ["count"] => println!("{}", store.from(b"").count()),
        // How long do so many writes take, with so many entries each?
        ["measure", entries, together] => {
            let (entries, together): (usize, usize) = (entries.parse()?, together.parse()?);
            let keys: Vec<String> = (0..entries)
                .map(|i| format!("guest/{:08}", i * 7919 % entries))
                .collect();
            let start = Instant::now();
            let mut slowest = start.elapsed();
            for some in keys.chunks(together) {
                let one = Instant::now();
                let changes: Vec<_> = some
                    .iter()
                    .map(|key| (key.as_bytes(), Some(&[b'x'; 100][..])))
                    .collect();
                store.write(&changes)?;
                slowest = slowest.max(one.elapsed());
            }
            let per_second = entries as f64 / start.elapsed().as_secs_f64();
            println!(
                "{per_second:>9.0} entries per second, slowest write {slowest:.1?}, {} tables",
                store.files()
            );
        }
        _ => bail!(
            "commands: put KEY VALUE, get KEY, del KEY, list FROM, rush, count, measure ENTRIES TOGETHER"
        ),
    }
    Ok(())
}
