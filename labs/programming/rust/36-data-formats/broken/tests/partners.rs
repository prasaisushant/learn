use orders::{Order, from_app, from_hotel, from_web};

fn order(customer: &str, drink: &str, cups: u8, cents: u32) -> Order {
    Order::new(customer, drink, cups, cents).unwrap()
}

#[test]
fn web_good() {
    let json = r#"{"customerName": "Null", "type": "Latte", "cupCount": 2, "price": 9.0}"#;
    assert_eq!(from_web(json), Ok(order("Null", "Latte", 2, 900)));
    let one = r#"{"customerName": "Ada", "type": "Tea", "price": 2.8}"#;
    assert_eq!(from_web(one), Ok(order("Ada", "Tea", 1, 280)));
}

#[test]
fn web_cents_are_exact() {
    for cents in [1, 29, 57, 58, 115, 1999, 435, 999_999] {
        let euros = f64::from(cents) / 100.0;
        let json = format!(r#"{{"customerName": "Ada", "type": "Tea", "price": {euros}}}"#);
        assert_eq!(from_web(&json).unwrap().cents, cents);
    }
}

#[test]
fn web_new_fields_are_ignored() {
    let json = r#"{"customerName": "Ada", "type": "Tea", "price": 2.8, "campaign": "winter"}"#;
    assert!(from_web(json).is_ok());
}

#[test]
fn web_bad() {
    for json in [
        r#"{"customerName": null, "type": "Tea", "price": 2.8}"#,
        r#"{"customerName": "  ", "type": "Tea", "price": 2.8}"#,
        r#"{"customerName": "Ada", "type": "Tea", "price": -2.8}"#,
        r#"{"customerName": "Ada", "type": "Tea", "price": 1e300}"#,
        r#"{"customerName": "Ada", "type": "Tea", "cupCount": 0, "price": 1}"#,
        r#"{"customerName": "Ada", "price": 1}"#,
    ] {
        assert!(from_web(json).is_err(), "{json}");
    }
}

#[test]
fn app_events() {
    let lines = r#"{"event":"ordered","customer":"Ada","drink":"Tea","cups":1,"cents":280}
{"event":"ordered","customer":"Ben","drink":"Latte","cups":2,"cents":900}
{"event":"opened_app","customer":"Zoë"}
{"event":"cancelled","customer":"Ada"}"#;
    assert_eq!(from_app(lines), Ok(vec![order("Ben", "Latte", 2, 900)]));
    assert_eq!(from_app(""), Ok(vec![]));
}

#[test]
fn app_errors_name_the_line() {
    let lines = "{\"event\":\"opened_app\"}\n{\"event\":\"ordered\",\"customer\":\"Ada\"}";
    let problem = from_app(lines).unwrap_err();
    assert!(problem.starts_with("line 2: "), "{problem}");
}

#[test]
fn hotel_table() {
    let table = "Guest,Drink,Cups,Cents\n\"Ada, room 4\",Tea,1,280\nBen,Tea,many,280\nZoë,Tea,0,0\nLena,Latte,1,450\n";
    let (orders, problems) = from_hotel(table);
    assert_eq!(
        orders,
        [
            order("Ada, room 4", "Tea", 1, 280),
            order("Lena", "Latte", 1, 450)
        ]
    );
    assert_eq!(problems.len(), 2, "{problems:?}");
}
