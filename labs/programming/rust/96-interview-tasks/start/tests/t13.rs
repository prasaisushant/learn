use tasks::t13::{entry, recover};

#[test]
fn a_power_cut_at_every_byte() {
    let all = [entry(b"latte=350"), entry(b"tea=280"), entry(b"cocoa=400")];
    let log = all.concat();
    for cut in 0..=log.len() {
        let mut ends = 0;
        let whole = all.iter().take_while(|e| {
            let fits = ends + e.len() <= cut;
            ends += if fits { e.len() } else { 0 };
            fits
        });
        let count = whole.count();
        let (entries, good) = recover(&log[..cut]);
        assert_eq!((entries.len(), good), (count, ends), "cut after {cut} bytes");
    }
}

#[test]
fn a_flipped_bit_ends_the_log() {
    let mut log = [entry(b"latte=350"), entry(b"tea=280"), entry(b"cocoa=400")].concat();
    let second = entry(b"latte=350").len();
    log[second + 9] ^= 1;
    assert_eq!(recover(&log), (vec![&b"latte=350"[..]], second));
}

#[test]
fn zeros_at_the_end() {
    let mut log = entry(b"latte=350");
    let good = log.len();
    log.extend([0; 100]);
    assert_eq!(recover(&log), (vec![&b"latte=350"[..]], good));
}
