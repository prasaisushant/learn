// Story: `collect` wants to take the result out of a borrowed job.
// Owner: the job, afterwards the caller.
// Repair: `take()` leaves `None`.
struct Job {
    result: Option<String>,
}

fn collect(job: &mut Job) -> Option<String> {
    job.result.take()
}

pub fn run() -> String {
    let mut job = Job {
        result: Some("done".to_string()),
    };
    let first = collect(&mut job);
    let second = collect(&mut job);
    format!("{first:?} {second:?}")
}
