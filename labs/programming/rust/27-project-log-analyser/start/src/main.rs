use loglens::summary::Summary;
use std::fs::File;
use std::io::{self, BufReader, BufWriter, ErrorKind, Write};
use std::process::ExitCode;

const USAGE: &str = "usage: loglens [--top N] FILE...   (FILE - is standard input)";

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        // `loglens ... | head` closes the pipe early. That is no error.
        Err(e) if is_broken_pipe(&e) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("loglens: {e:#}");
            ExitCode::from(2)
        }
    }
}

fn is_broken_pipe(error: &anyhow::Error) -> bool {
    let io = error.downcast_ref::<io::Error>();
    io.is_some_and(|e| e.kind() == ErrorKind::BrokenPipe)
}

fn run() -> anyhow::Result<()> {
    use anyhow::Context;

    let mut top = 5;
    let mut files = Vec::new();
    let mut args = std::env::args().skip(1);
    while let Some(arg) = args.next() {
        if arg == "--top" {
            let number = args.next().context(USAGE)?;
            top = number
                .parse()
                .with_context(|| format!("bad number {number:?}"))?;
        } else {
            files.push(arg);
        }
    }
    anyhow::ensure!(!files.is_empty(), USAGE);

    let mut summary = Summary::default();
    for file in &files {
        if file == "-" {
            summary.read(io::stdin().lock()).context("standard input")?;
        } else {
            let input = File::open(file).with_context(|| file.clone())?;
            let input = BufReader::with_capacity(256 * 1024, input);
            summary.read(input).with_context(|| file.clone())?;
        }
    }

    let mut out = BufWriter::new(io::stdout().lock());
    summary.write(&mut out, top)?;
    out.flush()?;
    Ok(())
}
