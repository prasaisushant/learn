use std::fmt;
use std::process::ExitCode;

#[derive(Debug)]
enum DeliveryError {
    Read {
        path: String,
        source: std::io::Error,
    },
    NoAmount {
        line: usize,
        name: String,
    },
    BadAmount {
        line: usize,
        found: String,
    },
    Twice {
        line: usize,
        name: String,
    },
}

impl fmt::Display for DeliveryError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Read { path, source } => write!(f, "cannot read {path}: {source}"),
            Self::NoAmount { line, name } => {
                write!(
                    f,
                    "line {line}: {name} has no amount, expected \"name amount\""
                )
            }
            Self::BadAmount { line, found } => write!(f, "line {line}: {found:?} is not a number"),
            Self::Twice { line, name } => write!(f, "line {line}: {name} is there twice"),
        }
    }
}

// The cause of `Read` is already part of the sentence, so there is no `source` method.
impl std::error::Error for DeliveryError {}

fn load(path: &str) -> Result<u32, DeliveryError> {
    let text = std::fs::read_to_string(path).map_err(|source| DeliveryError::Read {
        path: path.to_string(),
        source,
    })?;
    let mut seen: Vec<&str> = Vec::new();
    let mut sum = 0;
    for (i, row) in text.lines().enumerate() {
        let line = i + 1;
        let (name, amount) = row.split_once(' ').ok_or(DeliveryError::NoAmount {
            line,
            name: row.to_string(),
        })?;
        if seen.contains(&name) {
            return Err(DeliveryError::Twice {
                line,
                name: name.to_string(),
            });
        }
        seen.push(name);
        sum += amount
            .parse::<u32>()
            .map_err(|_| DeliveryError::BadAmount {
                line,
                found: amount.to_string(),
            })?;
    }
    Ok(sum)
}

fn main() -> ExitCode {
    if let Some(path) = std::env::args().nth(1) {
        return match load(&path) {
            Ok(sum) => {
                println!("{path}: {sum}");
                ExitCode::SUCCESS
            }
            Err(problem) => {
                eprintln!("{problem}");
                ExitCode::FAILURE
            }
        };
    }
    for name in ["good", "word", "short", "twice", "none"] {
        match load(&format!("data/{name}.txt")) {
            Ok(sum) => println!("{name}: {sum}"),
            Err(problem) => println!("{name}: {problem}"),
        }
    }
    ExitCode::SUCCESS
}
