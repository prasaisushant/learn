use std::rc::Rc;
use unsafe_rust::Ring;

#[test]
fn first_in_first_out() {
    let mut ring = Ring::<_, 3>::new();
    assert!(ring.is_empty());
    assert_eq!(ring.pop_front(), None);
    ring.push_back("Ada");
    ring.push_back("Ben");
    assert_eq!(ring.len(), 2);
    assert_eq!(ring.pop_front(), Some("Ada"));
    assert_eq!(ring.pop_front(), Some("Ben"));
    assert_eq!(ring.pop_front(), None);
}

#[test]
fn goes_round_many_times() {
    let mut ring = Ring::<String, 4>::new();
    for n in 0..50 {
        ring.push_back(n.to_string());
        ring.push_back((n * 100).to_string());
        assert_eq!(ring.pop_front().unwrap(), n.to_string());
        assert_eq!(ring.pop_front().unwrap(), (n * 100).to_string());
    }
}

#[test]
fn a_full_ring_throws_away_the_oldest() {
    let mut ring = Ring::<String, 2>::new();
    ring.push_back("Ada".into());
    ring.push_back("Ben".into());
    ring.push_back("Zoë".into());
    assert_eq!(ring.iter().collect::<Vec<_>>(), ["Ben", "Zoë"]);
}

#[test]
fn works_with_numbers() {
    let mut ring = Ring::<u32, 4>::new();
    for n in 0..100 {
        ring.push_back(n);
    }
    assert_eq!(ring.iter().sum::<u32>(), 96 + 97 + 98 + 99);
    ring.clear();
}

/// `Rc` counts for us: is every element dropped exactly once?
#[test]
fn nothing_is_lost_and_nothing_is_dropped_twice() {
    let cup = Rc::new(());
    let mut ring = Ring::<_, 4>::new();
    for _ in 0..6 {
        ring.push_back(Rc::clone(&cup));
    }
    assert_eq!(Rc::strong_count(&cup), 5, "4 in the ring and our own");
    ring.clear();
    assert_eq!(Rc::strong_count(&cup), 1, "after clear");
    ring.push_back(Rc::clone(&cup));
    ring.push_back(Rc::clone(&cup));
    drop(ring);
    assert_eq!(Rc::strong_count(&cup), 1, "after drop");
}
