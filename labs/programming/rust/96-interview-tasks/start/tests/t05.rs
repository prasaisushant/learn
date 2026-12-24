use tasks::t05::Cache;

#[test]
fn the_longest_unused_one_goes() {
    let mut cache = Cache::new(2);
    cache.put("latte", 350);
    cache.put("tea", 280);
    assert_eq!(cache.get(&"latte"), Some(&350)); // now tea is the older one
    cache.put("cocoa", 400);
    assert_eq!(cache.get(&"tea"), None);
    assert_eq!(cache.get(&"latte"), Some(&350));
    assert_eq!(cache.len(), 2);
}

#[test]
fn replacing_is_not_adding() {
    let mut cache = Cache::new(2);
    cache.put("latte", 350);
    cache.put("tea", 280);
    cache.put("latte", 370);
    assert_eq!(cache.len(), 2);
    cache.put("cocoa", 400);
    assert_eq!(cache.get(&"latte"), Some(&370));
    assert_eq!(cache.get(&"tea"), None);
}

#[test]
fn a_cache_without_room() {
    let mut cache = Cache::new(0);
    cache.put("latte", 350);
    assert!(cache.is_empty());
}

#[test]
fn it_never_grows_beyond_the_limit() {
    let mut cache = Cache::new(100);
    for i in 0..100_000u32 {
        cache.put(i % 777, i);
        cache.get(&(i % 13));
        assert!(cache.len() <= 100);
    }
}
