use opening::{is_open, minute_of_week, next_opening, show};
use std::process::ExitCode;

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [day, time] = args.as_slice() else {
        eprintln!("usage: opening DAY HH:MM");
        return ExitCode::from(2);
    };
    match minute_of_week(day, time) {
        Ok(minute) if is_open(minute) => {
            println!("open");
            ExitCode::SUCCESS
        }
        Ok(minute) => {
            println!("closed, opens {}", show(next_opening(minute)));
            ExitCode::from(1)
        }
        Err(problem) => {
            eprintln!("opening: {problem}");
            ExitCode::from(2)
        }
    }
}
