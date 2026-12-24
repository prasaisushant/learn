//! Opening hours of the café, in minutes of the week. 0 is Monday 00:00.

pub const WEEK: u32 = 7 * DAY;
const DAY: u32 = 24 * 60;
const DAYS: [&str; 7] = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];

/// First and last minute of a day (0 is Monday). The last one no longer counts.
fn hours(day: u32) -> Option<(u32, u32)> {
    match day {
        0..=4 => Some((7 * 60, 18 * 60)),
        5 => Some((9 * 60, 16 * 60)),
        _ => None,
    }
}

pub fn is_open(minute: u32) -> bool {
    let minute = minute % WEEK;
    hours(minute / DAY).is_some_and(|(from, to)| (from..=to).contains(&(minute % DAY)))
}

/// The next minute in which the café is open. This can be the given one.
pub fn next_opening(minute: u32) -> u32 {
    let minute = minute % WEEK;
    if is_open(minute) {
        return minute;
    }
    let today = minute / DAY;
    for day in today..7 {
        if let Some((from, _)) = hours(day) {
            let opening = day * DAY + from;
            if opening > minute {
                return opening % WEEK;
            }
        }
    }
    // Next week, on Monday.
    DAY + 7 * 60
}

pub fn minute_of_week(day: &str, time: &str) -> Result<u32, String> {
    let day = DAYS
        .iter()
        .position(|d| d.eq_ignore_ascii_case(day))
        .ok_or_else(|| format!("unknown day {day:?}"))?;
    let bad = || format!("bad time {time:?}");
    let (hour, minute) = time.split_once(':').ok_or_else(bad)?;
    let hour: u32 = hour.parse().map_err(|_| bad())?;
    let minute: u32 = minute.parse().map_err(|_| bad())?;
    if hour > 24 || minute > 59 {
        return Err(bad());
    }
    Ok(day as u32 * DAY + hour * 60 + minute)
}

pub fn show(minute: u32) -> String {
    let minute = minute % WEEK;
    let day = DAYS[(minute / DAY) as usize];
    format!("{day} {:02}:{:02}", minute % DAY / 60, minute % 60)
}
