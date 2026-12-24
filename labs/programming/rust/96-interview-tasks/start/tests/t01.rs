use std::io::{self, BufReader, Read};
use tasks::t01::top;

#[test]
fn counts_and_sorts() {
    let log = "10.0.0.2 /menu\n10.0.0.1 /menu\n\n10.0.0.3 /\n10.0.0.3 /order\n10.0.0.1 /order\n";
    let want = vec![("10.0.0.1".to_string(), 2), ("10.0.0.3".to_string(), 2)];
    assert_eq!(top(log.as_bytes(), 2).unwrap(), want);
}

#[test]
fn fewer_than_wanted() {
    assert_eq!(top("a x\n".as_bytes(), 10).unwrap().len(), 1);
    assert!(top("".as_bytes(), 10).unwrap().is_empty());
}

#[test]
fn a_read_error_is_reported() {
    struct Broken;
    impl Read for Broken {
        fn read(&mut self, _: &mut [u8]) -> io::Result<usize> {
            Err(io::Error::other("the disk is ill"))
        }
    }
    let log = "a x\n".as_bytes().chain(Broken);
    assert!(top(BufReader::new(log), 1).is_err());
}
