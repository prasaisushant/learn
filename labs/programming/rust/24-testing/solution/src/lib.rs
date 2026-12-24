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
    hours(minute / DAY).is_some_and(|(from, to)| (from..to).contains(&(minute % DAY)))
}

/// The next minute in which the café is open. This can be the given one.
pub fn next_opening(minute: u32) -> u32 {
    let minute = minute % WEEK;
    if is_open(minute) {
        return minute;
    }
    let today = minute / DAY;
    for day in today..=today + 7 {
        if let Some((from, _)) = hours(day % 7) {
            let opening = day * DAY + from;
            if opening > minute {
                return opening % WEEK;
            }
        }
    }
    unreachable!("the café opens on six of seven days")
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
    if hour > 23 || minute > 59 {
        return Err(bad());
    }
    Ok(day as u32 * DAY + hour * 60 + minute)
}

pub fn show(minute: u32) -> String {
    let minute = minute % WEEK;
    let day = DAYS[(minute / DAY) as usize];
    format!("{day} {:02}:{:02}", minute % DAY / 60, minute % 60)
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    fn at(day: &str, time: &str) -> u32 {
        minute_of_week(day, time).expect("the test has good values")
    }

    #[test]
    fn borders_of_the_day() {
        for (day, time, expected) in [
            ("wed", "06:59", false),
            ("wed", "07:00", true),
            ("wed", "17:59", true),
            ("wed", "18:00", false),
            ("sat", "08:59", false),
            ("sat", "09:00", true),
            ("sat", "16:00", false),
            ("sun", "12:00", false),
        ] {
            assert_eq!(is_open(at(day, time)), expected, "{day} {time}");
        }
    }

    #[test]
    fn days_and_times() {
        assert_eq!(minute_of_week("mon", "00:00"), Ok(0));
        assert_eq!(minute_of_week("SUN", "23:59"), Ok(WEEK - 1));
        for (day, time) in [
            ("mon", "24:00"),
            ("mon", "7"),
            ("mon", "07:60"),
            ("mon", "a:b"),
        ] {
            assert_eq!(minute_of_week(day, time), Err(format!("bad time {time:?}")));
        }
        assert_eq!(
            minute_of_week("moon", "07:00"),
            Err("unknown day \"moon\"".into())
        );
    }

    #[test]
    fn next_opening_by_hand() {
        for (day, time, expected) in [
            ("wed", "09:30", "wed 09:30"),
            ("wed", "05:00", "wed 07:00"),
            ("wed", "20:00", "thu 07:00"),
            ("fri", "18:00", "sat 09:00"),
            ("sat", "16:00", "mon 07:00"),
            ("sun", "10:00", "mon 07:00"),
        ] {
            assert_eq!(show(next_opening(at(day, time))), expected, "{day} {time}");
        }
    }

    proptest! {
        #[test]
        fn the_same_as_a_simple_loop(start in 0..WEEK) {
            let simple = (start..).find(|m| is_open(*m)).map(|m| m % WEEK);
            prop_assert_eq!(Some(next_opening(start)), simple);
        }

        #[test]
        fn there_and_back(minute in 0..WEEK) {
            let text = show(minute);
            let (day, time) = text.split_once(' ').expect("two words");
            prop_assert_eq!(minute_of_week(day, time), Ok(minute));
        }
    }
}
