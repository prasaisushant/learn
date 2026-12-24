//! mug: starts a program in a small container.

#![allow(dead_code)] // TODO: remove this line at the end

mod cgroup;
mod files;
mod inside;
mod lockdown;
mod outside;

use clap::{Args, Parser, Subcommand};
use std::path::PathBuf;
use std::process::ExitCode;

#[derive(Parser)]
#[command(version, about = "Starts a program in a small container")]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Starts a program in a container of its own.
    Run(Run),
    /// The second half: called by `run`, already in the new world.
    #[command(hide = true)]
    Inside(Inside),
}

#[derive(Args)]
pub struct Run {
    /// Name of the container, and of the computer inside.
    #[arg(long, default_value = "mug")]
    name: String,
    /// At most so much memory, for example 50M.
    #[arg(long)]
    memory: Option<String>,
    /// At most so many processes.
    #[arg(long)]
    pids: Option<u32>,
    /// At most so many processors, for example 0.5.
    #[arg(long)]
    cpus: Option<f64>,
    /// Folder with the file system. It is never changed.
    image: PathBuf,
    /// The program and its arguments.
    #[arg(last = true, required = true)]
    program: Vec<String>,
}

#[derive(Args)]
pub struct Inside {
    #[arg(long)]
    name: String,
    /// The cgroup that the program is to belong to.
    #[arg(long)]
    cgroup: Option<PathBuf>,
    image: PathBuf,
    /// An empty folder for putting the file system together.
    folder: PathBuf,
    #[arg(last = true, required = true)]
    program: Vec<String>,
}

fn main() -> ExitCode {
    let result = match Cli::parse().command {
        Command::Run(run) => outside::run(&run),
        Command::Inside(inside) => inside::start(&inside).map(|never| match never {}),
    };
    result.unwrap_or_else(|e| {
        eprintln!("mug: {e:#}");
        ExitCode::from(125) // Like Docker: the starter itself has failed.
    })
}
