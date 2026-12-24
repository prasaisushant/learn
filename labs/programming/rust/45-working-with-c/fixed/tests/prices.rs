use std::sync::Mutex;
use working_with_c::{PriceError, PriceList, sys};

/// The C side counts its memory for the whole program. So only one test at a time.
static ONE_AT_A_TIME: Mutex<()> = Mutex::new(());

/// Runs a test, and checks that C has got all of its memory back afterwards.
fn check(test: impl FnOnce(&mut PriceList)) {
    let _guard = ONE_AT_A_TIME.lock().unwrap_or_else(|e| e.into_inner());
    // SAFETY: no conditions.
    let before = unsafe { sys::prices_memory_in_use() };
    let mut list = PriceList::new();
    test(&mut list);
    drop(list);
    // SAFETY: no conditions.
    let after = unsafe { sys::prices_memory_in_use() };
    assert_eq!(
        after - before,
        0,
        "pieces of memory that nobody has given back"
    );
}

#[test]
fn add_and_look_up() {
    check(|list| {
        assert!(list.is_empty());
        assert_eq!(list.add("Latte", 380), Ok(()));
        assert_eq!(list.add("Heiße Schokolade", 420), Ok(()));
        assert_eq!(list.add("Latte", 1), Err(PriceError::Duplicate));
        assert_eq!(list.add("Tea\0", 280), Err(PriceError::BadName));
        assert_eq!(list.price("Latte"), Some(380));
        assert_eq!(list.price("Heiße Schokolade"), Some(420));
        assert_eq!(list.price("Soup"), None);
        assert_eq!(list.price("Latte\0"), None);
        assert_eq!(list.len(), 2);
    });
}

#[test]
fn the_list_can_be_full() {
    check(|list| {
        for n in 0..100 {
            assert_eq!(list.add(&format!("Drink {n}"), n), Ok(()));
        }
        assert_eq!(list.add("One more", 1), Err(PriceError::Full));
    });
}

#[test]
fn names_stay_as_they_are() {
    check(|list| {
        list.add("Latte", 380).unwrap();
        list.add("Tea", 280).unwrap();
        let first = list.name(0).unwrap();
        let second = list.name(1).unwrap();
        assert_eq!(first, "LATTE");
        assert_eq!(second, "TEA");
        assert!(list.name(2).is_none());
    });
}

#[test]
fn a_summary() {
    check(|list| {
        list.add("Latte", 380).unwrap();
        list.add("Tea", 280).unwrap();
        for _ in 0..3 {
            assert_eq!(list.summary(), "2 drinks, together 660 cents");
        }
    });
}

#[test]
fn walk_over_all() {
    check(|list| {
        list.add("Latte", 380).unwrap();
        list.add("Tea", 280).unwrap();
        let mut seen = Vec::new();
        list.for_each(|name, cents| seen.push(format!("{name}={cents}")));
        assert_eq!(seen, ["Latte=380", "Tea=280"]);
    });
}
