use std::fmt;
use std::fs::{self, File};
use std::io::{self, BufRead, BufReader, BufWriter, Write};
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
        let mut options = Self::default();
        let mut words = Vec::new();
        let mut flags_allowed = true;
        for arg in args {
            match arg.strip_prefix('-') {
                Some("-") if flags_allowed => flags_allowed = false,
                Some(flags) if flags_allowed && !flags.is_empty() => {
                    for flag in flags.chars() {
                        match flag {
                            'i' => options.ignore_case = true,
                            'n' => options.numbers = true,
                            'v' => options.invert = true,
                            'c' => options.count = true,
                            'r' => options.recursive = true,
                            other => return Err(UsageError::UnknownFlag(other)),
                        }
                    }
                }
                _ => words.push(arg),
            }
        }
        let mut words = words.into_iter();
        options.text = words.next().ok_or(UsageError::NoText)?;
        if options.ignore_case {
            options.text = options.text.to_lowercase();
        }
        options.files = words.collect();
        Ok(options)
    }

    fn matches(&self, line: &str) -> bool {
        let found = if self.ignore_case {
            line.to_lowercase().contains(&self.text)
        } else {
            line.contains(&self.text)
        };
        found != self.invert
    }
}

/// Searches one source. `name` stands in front of each hit, if there is one.
fn search(
    mut input: impl BufRead,
    name: Option<&Path>,
    options: &Options,
    out: &mut impl Write,
) -> io::Result<u64> {
    let binary = input.fill_buf()?.contains(&0);
    let mut buffer = Vec::new();
    let mut hits = 0;
    let mut number = 0;
    while input.read_until(b'\n', &mut buffer)? > 0 {
        number += 1;
        let line = String::from_utf8_lossy(&buffer);
        let line = line.trim_end_matches(['\n', '\r']);
        if options.matches(line) {
            hits += 1;
            if binary && !options.count {
                if let Some(name) = name {
                    writeln!(out, "{}: binary file matches", name.display())?;
                }
                return Ok(hits);
            }
            if !options.count {
                if let Some(name) = name {
                    write!(out, "{}:", name.display())?;
                }
                if options.numbers {
                    write!(out, "{number}:")?;
                }
                writeln!(out, "{line}")?;
            }
        }
        buffer.clear();
    }
    if options.count {
        if let Some(name) = name {
            write!(out, "{}:", name.display())?;
        }
        writeln!(out, "{hits}")?;
    }
    Ok(hits)
}

/// Collects the files below `path`. Problems are reported to `problem`, and the walk goes on.
fn walk(
    path: &Path,
    recursive: bool,
    files: &mut Vec<PathBuf>,
    problem: &mut dyn FnMut(&Path, String),
) {
    let is_dir = match fs::metadata(path) {
        Ok(data) => data.is_dir(),
        Err(e) => return problem(path, e.to_string()),
    };
    if !is_dir {
        return files.push(path.to_path_buf());
    }
    if !recursive {
        return problem(path, String::from("is a directory"));
    }
    let entries = match fs::read_dir(path).and_then(|e| e.collect::<Result<Vec<_>, _>>()) {
        Ok(entries) => entries,
        Err(e) => return problem(path, e.to_string()),
    };
    let mut paths: Vec<PathBuf> = entries
        .iter()
        .filter(|e| !e.file_type().is_ok_and(|t| t.is_symlink()))
        .map(|e| e.path())
        .collect();
    paths.sort();
    for path in &paths {
        walk(path, recursive, files, problem);
    }
}

/// Gives (found something, had a problem).
fn run(options: &Options, out: &mut impl Write) -> io::Result<(bool, bool)> {
    if options.files.is_empty() {
        let hits = search(io::stdin().lock(), None, options, out)?;
        return Ok((hits > 0, false));
    }
    let mut problems = false;
    let mut report = |path: &Path, text: String| {
        problems = true;
        eprintln!("mgrep: {}: {text}", path.display());
    };
    let mut files = Vec::new();
    for file in &options.files {
        walk(Path::new(file), options.recursive, &mut files, &mut report);
    }
    let many = options.recursive || options.files.len() > 1;
    let mut found = false;
    for file in &files {
        match File::open(file) {
            Ok(handle) => {
                let name = many.then_some(file.as_path());
                found |= search(
                    BufReader::with_capacity(1 << 16, handle),
                    name,
                    options,
                    out,
                )? > 0;
            }
            Err(e) => report(file, e.to_string()),
        }
    }
    Ok((found, problems))
}

/// What scripts want to know.
fn code(found: bool, problem: bool) -> u8 {
    match (found, problem) {
        (_, true) => 2,
        (true, false) => 0,
        (false, false) => 1,
    }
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
        Ok((found, problem)) => ExitCode::from(code(found, problem)),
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
    fn one_missing_file_does_not_stop_the_search() {
        let mut out = Vec::new();
        let result = run(&options("pause notes/none.txt notes/a.txt"), &mut out);
        assert_eq!(result.map_err(|e| e.to_string()), Ok((true, true)));
        assert_eq!(
            String::from_utf8_lossy(&out),
            "notes/a.txt:pause on Tuesday\n"
        );
    }

    #[test]
    fn exit_codes() {
        assert_eq!(code(true, false), 0);
        assert_eq!(code(false, false), 1);
        assert_eq!(code(true, true), 2);
    }
}
