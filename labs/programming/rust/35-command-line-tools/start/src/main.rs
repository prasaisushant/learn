//! `stock`: looks after the bean stock in a small text file.

use anyhow::{Context, bail};
use clap::{Parser, Subcommand};
use serde::Serialize;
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
        // TODO: --format and --below
    },
    // TODO: Take and Add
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

// TODO: save(path, bags): write FILE.tmp first, then rename it.

fn run(cli: Cli) -> anyhow::Result<()> {
    let bags = load(&cli.file)?;
    match cli.command {
        // TODO: the right form, on a stdout that may be closed or full
        Command::List {} => println!("{bags:?}"),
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
