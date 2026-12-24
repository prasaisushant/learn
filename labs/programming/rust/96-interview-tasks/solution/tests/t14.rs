use tasks::t14::pair_mut;

#[test]
fn swaps_two() {
    let mut tills = vec![String::from("one"), String::from("two"), String::from("three")];
    let (last, first) = pair_mut(&mut tills, 2, 0).unwrap();
    std::mem::swap(last, first);
    first.push('!');
    assert_eq!(tills, ["three!", "two", "one"]);
}

#[test]
fn refuses_what_would_be_wrong() {
    let mut tills = [1, 2, 3];
    assert!(pair_mut(&mut tills, 1, 1).is_none());
    assert!(pair_mut(&mut tills, 0, 3).is_none());
    assert!(pair_mut(&mut tills, 3, 0).is_none());
    assert!(pair_mut::<u8>(&mut [], 0, 1).is_none());
}
