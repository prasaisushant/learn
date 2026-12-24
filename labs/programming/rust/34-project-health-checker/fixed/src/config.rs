//! Reads the list of addresses.

use std::time::Duration;

#[derive(Debug, Clone, PartialEq)]
pub enum Kind {
    /// Only connect: is somebody there?
    Tcp,
    /// Also ask for this path, and expect a status from 200 to 399.
    Http { path: String },
}

#[derive(Debug, Clone, PartialEq)]
pub struct Target {
    pub name: String,
    /// `host:port`
    pub address: String,
    pub kind: Kind,
    pub every: Duration,
}

/// One line per address: `NAME SECONDS tcp://HOST:PORT` or `NAME SECONDS http://HOST[:PORT]/PATH`.
/// Empty lines and lines with `#` are skipped. Gives all mistakes at once.
pub fn parse(text: &str) -> Result<Vec<Target>, Vec<String>> {
    let mut targets = Vec::new();
    let mut mistakes = Vec::new();
    for (number, line) in (1..).zip(text.lines()) {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        match parse_line(line) {
            Ok(target) => targets.push(target),
            Err(problem) => mistakes.push(format!("line {number}: {problem}")),
        }
    }
    if mistakes.is_empty() {
        Ok(targets)
    } else {
        Err(mistakes)
    }
}

fn parse_line(line: &str) -> Result<Target, String> {
    let words: Vec<_> = line.split_whitespace().collect();
    let [name, seconds, url] = words[..] else {
        return Err("expected NAME SECONDS URL".into());
    };
    let every = match seconds.parse() {
        Ok(n @ 1..=86_400) => Duration::from_secs(n),
        _ => return Err(format!("bad number of seconds {seconds:?}")),
    };
    let (address, kind) = if let Some(address) = url.strip_prefix("tcp://") {
        (address.to_string(), Kind::Tcp)
    } else if let Some(rest) = url.strip_prefix("http://") {
        let (host, path) = rest.split_once('/').unwrap_or((rest, ""));
        let port = if host.contains(':') { "" } else { ":80" };
        let path = format!("/{path}");
        (format!("{host}{port}"), Kind::Http { path })
    } else {
        return Err(format!("unknown kind of address {url:?}"));
    };
    if !address.contains(':') {
        return Err(format!("the port is missing in {url:?}"));
    }
    Ok(Target {
        name: name.into(),
        address,
        kind,
        every,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn good_lines() {
        let text = "# the café\n\nshop 30 http://shop.example/health\ntill 5 tcp://10.0.0.7:9000\n";
        let targets = parse(text).expect("all lines are good");
        let path = "/health".to_string();
        assert_eq!(targets[0].address, "shop.example:80");
        assert_eq!(targets[0].kind, Kind::Http { path });
        assert_eq!(targets[1].kind, Kind::Tcp);
        assert_eq!(targets[1].every, Duration::from_secs(5));
    }

    #[test]
    fn all_mistakes_at_once() {
        let text = "shop http://a/\nshop 0 http://a/\ntill 5 tcp://nowhere\nx 5 ftp://a:1";
        let mistakes = parse(text).unwrap_err();
        assert_eq!(mistakes.len(), 4);
        assert!(mistakes[2].starts_with("line 3: the port is missing"));
    }
}
