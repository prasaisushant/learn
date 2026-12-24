use tasks::t06::RunsExt;

#[test]
fn groups_neighbours() {
    let runs: Vec<_> = "aaba".chars().runs().collect();
    assert_eq!(runs, [('a', 2), ('b', 1), ('a', 1)]);
    assert_eq!(std::iter::empty::<u8>().runs().next(), None);
}

#[test]
fn it_is_lazy() {
    // An endless input: 0 0 0 1 1 1 2 2 2 ...
    let runs: Vec<_> = (0u64..).map(|n| n / 3).runs().take(2).collect();
    assert_eq!(runs, [(0, 3), (1, 3)]);
}

#[test]
fn works_with_borrowed_things() {
    let status = [String::from("ok"), String::from("ok"), String::from("bad")];
    let longest = status.iter().runs().max_by_key(|(_, n)| *n);
    assert_eq!(longest, Some((&status[0], 2)));
}
