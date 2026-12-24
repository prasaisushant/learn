//! guard --time SECONDS [--grace SECONDS] [--files NUMBER] -- PROGRAM [ARGUMENTS]

use linux::{Limits, guard};
use std::ffi::OsString;
use std::process::ExitCode;
use std::time::Duration;

fn main() -> ExitCode {
    match read_arguments() {
        Ok((limits, program)) => match guard(&limits, &program) {
            Ok(code) => ExitCode::from(code),
            Err(e) => {
                eprintln!("guard: {}: {e}", program[0].display());
                ExitCode::from(127)
            }
        },
        Err(message) => {
            eprintln!("guard: {message}");
            eprintln!("usage: guard [--time S] [--grace S] [--files N] -- PROGRAM [ARGUMENTS]");
            ExitCode::from(2)
        }
    }
}

fn read_arguments() -> Result<(Limits, Vec<OsString>), String> {
    let mut limits = Limits::default();
    let mut arguments = std::env::args_os().skip(1);
    while let Some(argument) = arguments.next() {
        if argument == "--" {
            break;
        }
        let name = argument.to_string_lossy().into_owned();
        let value = arguments.next().ok_or(format!("{name} needs a value"))?;
        let value = value.to_string_lossy();
        let seconds = || {
            let seconds: f64 = value
                .parse()
                .map_err(|_| format!("{value} is not a number"))?;
            Duration::try_from_secs_f64(seconds).map_err(|e| e.to_string())
        };
        match &*name {
            "--time" => limits.time = Some(seconds()?),
            "--grace" => limits.grace = seconds()?,
            "--files" => {
                limits.files = Some(
                    value
                        .parse()
                        .map_err(|_| format!("{value} is not a number"))?,
                )
            }
            _ => return Err(format!("{name} is unknown")),
        }
    }
    let program: Vec<OsString> = arguments.collect();
    if program.is_empty() {
        return Err("no program given".into());
    }
    Ok((limits, program))
}
