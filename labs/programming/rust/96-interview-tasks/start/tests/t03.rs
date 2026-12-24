use tasks::t03::{average, change, short};

#[test]
fn short_names() {
    assert_eq!(short("Bruna", 3), "Bru");
    assert_eq!(short("Zoë", 3), "Zoë");
    assert_eq!(short("Zoë", 2), "Zo");
    assert_eq!(short("Al", 5), "Al");
    assert_eq!(short("Al", 0), "");
}

#[test]
fn averages() {
    assert_eq!(average(&[300, 400]), Some(350));
    assert_eq!(average(&[]), None);
    assert_eq!(average(&[u32::MAX, u32::MAX]), Some(u32::MAX));
}

#[test]
fn change_for_the_guest() {
    assert_eq!(change(500, 350), Some(150));
    assert_eq!(change(300, 350), None);
}
