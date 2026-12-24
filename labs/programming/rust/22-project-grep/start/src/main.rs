// Replace the todo!() step by step. The tests at the end tell you how far you are.
#![allow(dead_code)]

use std::fmt;
use std::io::{self, BufRead, BufWriter, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

#[derive(Debug, Default, PartialEq)]
struct Options {
    text: String,
    files: Vec<String>,
    ignore_case: bool,
    numbers: bool,
    invert: bool,
    count: bool,
    recursive: bool,
}

#[derive(Debug, PartialEq)]
enum UsageError {
    UnknownFlag(char),
    NoText,
}

impl fmt::Display for UsageError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::UnknownFlag(c) => write!(f, "unknown option -{c}"),
            Self::NoText => write!(f, "the text to search for is missing"),
        }
    }
}

impl Options {
    fn parse(args: impl IntoIterator<Item = String>) -> Result<Self, UsageError> {
        let _ = args.into_iter();
        todo!("step 2")
    }

    fn matches(&self, line: &str) -> bool {
        todo!("step 1, {line}")
    }
}

/// Searches one source. `name` stands in front of each hit, if there is one.
fn search(
    input: impl BufRead,
    name: Option<&Path>,
    options: &Options,
    out: &mut impl Write,
) -> io::Result<u64> {
    todo!(
        "step 3, {name:?} {options:?} {} {}",
        size_of_val(&input),
        size_of_val(out)
    )
}

/// Collects the files below `path`. Problems are reported to `problem`, and the walk goes on.
fn walk(
    path: &Path,
    recursive: bool,
    files: &mut Vec<PathBuf>,
    problem: &mut dyn FnMut(&Path, String),
) {
    todo!(
        "step 4, {path:?} {recursive} {files:?} {}",
        size_of_val(problem)
    )
}

/// Gives (found something, had a problem).
fn run(options: &Options, out: &mut impl Write) -> io::Result<(bool, bool)> {
    todo!("step 5, {options:?} {}", size_of_val(out))
}

fn main() -> ExitCode {
    let options = match Options::parse(std::env::args().skip(1)) {
        Ok(options) => options,
        Err(problem) => {
            eprintln!("mgrep: {problem}\nusage: mgrep [-invcr] TEXT [FILE...]");
            return ExitCode::from(2);
        }
    };
    let mut out = BufWriter::new(io::stdout().lock());
    match run(&options, &mut out).and_then(|result| out.flush().map(|()| result)) {
        Ok((_, true)) => ExitCode::from(2),
        Ok((true, false)) => ExitCode::SUCCESS,
        Ok((false, false)) => ExitCode::from(1),
        Err(e) if e.kind() == io::ErrorKind::BrokenPipe => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("mgrep: {e}");
            ExitCode::from(2)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn options(line: &str) -> Options {
        Options::parse(line.split(' ').map(String::from)).expect("the test has good arguments")
    }

    fn found(line: &str, text: &[u8]) -> String {
        let mut out = Vec::new();
        search(text, None, &options(line), &mut out).expect("memory has no errors");
        String::from_utf8_lossy(&out).to_string()
    }

    #[test]
    fn plain_search() {
        assert_eq!(found("pause", b"a pause\nmilk\nPause\n"), "a pause\n");
    }

    #[test]
    fn flags_can_be_combined() {
        assert_eq!(
            found("-in pause", b"a pause\nmilk\nPause"),
            "1:a pause\n3:Pause\n"
        );
        assert_eq!(found("-vc pause", b"a pause\nmilk\nPause"), "2\n");
    }

    #[test]
    fn capital_letters_in_the_search_text() {
        assert_eq!(found("-i TODO", b"milk\n// todo\n"), "// todo\n");
    }

    #[test]
    fn no_utf8_is_no_problem() {
        assert_eq!(found("lait", b"caf\xe9 au lait\n"), "caf\u{fffd} au lait\n");
    }

    #[test]
    fn wrong_arguments() {
        let parse = |line: &str| Options::parse(line.split(' ').map(String::from));
        assert_eq!(parse("-x a"), Err(UsageError::UnknownFlag('x')));
        assert_eq!(parse("-n"), Err(UsageError::NoText));
        assert_eq!(parse("-- -n").map(|o| o.text), Ok(String::from("-n")));
    }

    #[test]
    fn exit_codes() {
        let code = |line: &str| {
            let (found, problem) =
                run(&options(line), &mut Vec::new()).expect("memory has no errors");
            (found, problem)
        };
        assert_eq!(code("pause notes/a.txt"), (true, false));
        assert_eq!(code("mocha notes/a.txt"), (false, false));
        assert_eq!(code("pause notes/none.txt notes/a.txt"), (true, true));
    }
}
