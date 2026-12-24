//! `stock`: looks after the bean stock in a small text file.

use anyhow::{Context, bail};
use clap::{Parser, Subcommand, ValueEnum};
use serde::Serialize;
use std::fs::File;
use std::io::{self, BufWriter, ErrorKind, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

/// Looks after the bean stock
#[derive(Parser)]
#[command(version, arg_required_else_help = true)]
struct Cli {
    /// The stock file
    #[arg(long, env = "STOCK_FILE", default_value = "stock.txt", global = true)]
    file: PathBuf,

    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Show the stock
    List {
        #[arg(long, value_enum, default_value_t = Format::Table)]
        format: Format,
        /// Only kinds with less than this
        #[arg(long, value_name = "KILOS")]
        below: Option<u32>,
    },
    /// Take beans out of the stock
    Take {
        kind: String,
        #[arg(value_parser = clap::value_parser!(u32).range(1..))]
        kilos: u32,
    },
    /// Put beans into the stock
    Add {
        kind: String,
        #[arg(value_parser = clap::value_parser!(u32).range(1..))]
        kilos: u32,
    },
}

#[derive(Clone, Copy, ValueEnum)]
enum Format {
    Table,
    Json,
}

#[derive(Debug, Serialize)]
struct Bag {
    kind: String,
    kilos: u32,
}

/// One bag per line: `KIND KILOS`.
fn load(path: &Path) -> anyhow::Result<Vec<Bag>> {
    let text =
        std::fs::read_to_string(path).with_context(|| format!("cannot read {}", path.display()))?;
    let mut bags = Vec::new();
    for (number, line) in text.lines().enumerate() {
        let bag = line.split_once(' ').and_then(|(kind, kilos)| {
            let kilos = kilos.trim().parse().ok()?;
            Some(Bag {
                kind: kind.to_string(),
                kilos,
            })
        });
        match bag {
            Some(bag) => bags.push(bag),
            None => bail!(
                "{}, line {}: expected KIND KILOS",
                path.display(),
                number + 1
            ),
        }
    }
    Ok(bags)
}

/// Writes beside the old file first, then swaps the names.
fn save(path: &Path, bags: &[Bag]) -> anyhow::Result<()> {
    let mut beside = path.as_os_str().to_owned();
    beside.push(".tmp");
    let beside = PathBuf::from(beside);
    let mut out = BufWriter::new(File::create(&beside).context("cannot create the new file")?);
    for bag in bags {
        writeln!(out, "{} {}", bag.kind, bag.kilos)?;
    }
    out.flush()?;
    out.get_ref().sync_all()?;
    std::fs::rename(&beside, path).context("cannot replace the stock file")
}

fn list(bags: &[Bag], format: Format, below: Option<u32>, out: &mut impl Write) -> io::Result<()> {
    let limit = below.unwrap_or(u32::MAX);
    let chosen: Vec<&Bag> = bags
        .iter()
        .filter(|b| below.is_none() || b.kilos < limit)
        .collect();
    match format {
        Format::Table => {
            for bag in chosen {
                writeln!(out, "{:<10}{:>4} kg", bag.kind, bag.kilos)?;
            }
        }
        Format::Json => {
            serde_json::to_writer(&mut *out, &chosen)?;
            writeln!(out)?;
        }
    }
    out.flush()
}

fn run(cli: Cli) -> anyhow::Result<()> {
    let mut bags = load(&cli.file)?;
    match cli.command {
        Command::List { format, below } => {
            let mut out = BufWriter::new(io::stdout().lock());
            match list(&bags, format, below, &mut out) {
                Err(e) if e.kind() == ErrorKind::BrokenPipe => {}
                other => other.context("cannot write the list")?,
            }
        }
        Command::Take { kind, kilos } => {
            let Some(bag) = bags.iter_mut().find(|b| b.kind == kind) else {
                bail!("there is no {kind}");
            };
            let Some(left) = bag.kilos.checked_sub(kilos) else {
                bail!("only {} kg of {kind} left", bag.kilos);
            };
            bag.kilos = left;
            save(&cli.file, &bags)?;
            eprintln!("{left} kg of {kind} left");
        }
        Command::Add { kind, kilos } => {
            match bags.iter_mut().find(|b| b.kind == kind) {
                Some(bag) => bag.kilos = bag.kilos.checked_add(kilos).context("too much")?,
                None => bags.push(Bag { kind, kilos }),
            }
            save(&cli.file, &bags)?;
        }
    }
    Ok(())
}

fn main() -> ExitCode {
    match run(Cli::parse()) {
        Ok(()) => ExitCode::SUCCESS,
        Err(problem) => {
            eprintln!("error: {problem:#}");
            ExitCode::FAILURE
        }
    }
}

#[test]
fn the_description_is_consistent() {
    use clap::CommandFactory;
    Cli::command().debug_assert();
}
