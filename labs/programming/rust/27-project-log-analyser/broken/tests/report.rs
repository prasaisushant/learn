use loglens::summary::Summary;

const LOG: &str = r#"192.0.2.1 - - [23/Dec/2014:07:00:00 +0000] "GET / HTTP/1.1" 200 512 0.010
192.0.2.1 - - [23/Dec/2014:07:00:01 +0000] "GET /menu?lang=de HTTP/1.1" 200 512 0.010
this is no log line
192.0.2.9 - - [23/Dec/2014:08:00:00 +0000] "POST /order HTTP/1.1" 502 0 2.000
192.0.2.1 - - [23/Dec/2014:08:00:03 +0000] "GET /menu HTTP/1.1" 404 512 0.010"#;

const EXPECTED: &str = "\
requests               4
unreadable             1
status 2xx             2
status 3xx             0
status 4xx             1
status 5xx             1
p50              10.2 ms
p95            2031.6 ms
p99            2031.6 ms
p99.9          2031.6 ms

hour    requests    errors
   7           2         0
   8           2         1

most wanted
           2  /menu

most server errors
           1  192.0.2.9 /order
";

#[test]
fn the_whole_report() {
    let mut summary = Summary::default();
    summary
        .read(LOG.as_bytes())
        .expect("reading from memory works");
    let mut report = Vec::new();
    summary
        .write(&mut report, 1)
        .expect("writing to memory works");
    assert_eq!(String::from_utf8_lossy(&report), EXPECTED);
}

#[test]
fn an_endless_line_does_no_harm() {
    let mut log = vec![b'x'; 1_000_000];
    log.push(b'\n');
    log.extend_from_slice(LOG.as_bytes());
    let mut summary = Summary::default();
    summary
        .read(log.as_slice())
        .expect("reading from memory works");
    let mut report = Vec::new();
    summary
        .write(&mut report, 1)
        .expect("writing to memory works");
    assert!(String::from_utf8_lossy(&report).contains("unreadable             2"));
}
