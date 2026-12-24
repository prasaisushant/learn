use cellar::{Options, Store};
use rand::{RngExt, SeedableRng, rngs::StdRng};
use std::collections::BTreeMap;
use std::fs;
use std::path::Path;
use tempfile::tempdir;

/// So small that memory and tables are full all the time.
const TINY: Options = Options {
    memory: 2000,
    tables: 2,
};

fn all(store: &Store) -> BTreeMap<Vec<u8>, Vec<u8>> {
    store.from(b"").collect::<Result<_, _>>().unwrap()
}

fn log_of(folder: &Path) -> std::path::PathBuf {
    let list = fs::read_to_string(folder.join("list")).unwrap();
    folder.join(format!("{}.log", list.lines().next().unwrap()))
}

#[test]
fn like_a_map_but_after_a_restart_too() {
    for seed in 0..20 {
        let mut rng = StdRng::seed_from_u64(seed);
        let folder = tempdir().unwrap();
        let mut store = Store::open(&folder, TINY).unwrap();
        let mut map = BTreeMap::new();
        for step in 0..1500 {
            let key = format!("k{}", rng.random_range(0..200)).into_bytes();
            match rng.random_range(0..100) {
                0..60 => {
                    let value = vec![b'v'; rng.random_range(0..60)];
                    store.put(&key, &value).unwrap();
                    map.insert(key, value);
                }
                60..80 => {
                    store.delete(&key).unwrap();
                    map.remove(&key);
                }
                80..99 => assert_eq!(
                    store.get(&key).unwrap(),
                    map.get(&key).cloned(),
                    "seed {seed}, step {step}"
                ),
                _ => {
                    drop(store);
                    store = Store::open(&folder, TINY).unwrap();
                }
            }
        }
        assert_eq!(all(&store), map, "seed {seed}");
        let from: Vec<_> = store.from(b"k5").map(|e| e.unwrap().0).collect();
        assert_eq!(
            from,
            map.range(b"k5".to_vec()..)
                .map(|(k, _)| k.clone())
                .collect::<Vec<_>>()
        );
    }
}

/// The power fails while writing, at every possible byte.
#[test]
fn a_torn_log_gives_whole_writes_only() {
    let folder = tempdir().unwrap();
    let mut store = Store::open(&folder, Options::default()).unwrap();
    let mut ends = vec![0];
    for i in 0..5 {
        let (a, b) = (format!("a{i}"), format!("b{i}"));
        store
            .write(&[(a.as_bytes(), Some(b"1")), (b.as_bytes(), Some(b"2"))])
            .unwrap();
        ends.push(fs::metadata(log_of(folder.path())).unwrap().len());
    }
    drop(store);
    let whole = fs::read(log_of(folder.path())).unwrap();
    for cut in 0..=whole.len() {
        fs::write(log_of(folder.path()), &whole[..cut]).unwrap();
        let mut store = Store::open(&folder, Options::default()).unwrap();
        let writes = ends
            .iter()
            .filter(|&&end| end > 0 && end <= cut as u64)
            .count();
        assert_eq!(all(&store).len(), writes * 2, "cut after {cut} bytes");
        // And it must be possible to go on.
        store.put(b"new", b"3").unwrap();
        drop(store);
        assert_eq!(
            Store::open(&folder, Options::default())
                .unwrap()
                .get(b"new")
                .unwrap(),
            Some(b"3".to_vec())
        );
    }
}

/// Some file systems leave zeros at the end after a power cut.
#[test]
fn zeros_at_the_end_are_not_a_write() {
    let folder = tempdir().unwrap();
    Store::open(&folder, TINY)
        .unwrap()
        .put(b"tea", b"1")
        .unwrap();
    let mut log = fs::read(log_of(folder.path())).unwrap();
    log.extend([0; 100]);
    fs::write(log_of(folder.path()), log).unwrap();
    assert_eq!(all(&Store::open(&folder, TINY).unwrap()).len(), 1);
}

#[test]
fn a_damaged_table_is_an_error_and_not_a_lie() {
    let folder = tempdir().unwrap();
    let mut store = Store::open(&folder, TINY).unwrap();
    while store.files() == 0 {
        let key = fs::read_dir(&folder).unwrap().count() + all(&store).len();
        store
            .put(format!("{key:03}").as_bytes(), &[b'v'; 50])
            .unwrap();
    }
    let key = all(&store).into_keys().next().unwrap();
    drop(store);
    let table = fs::read_dir(&folder)
        .unwrap()
        .map(|f| f.unwrap().path())
        .find(|p| p.extension().is_some_and(|e| e == "table"));
    let table = table.unwrap();
    let mut bytes = fs::read(&table).unwrap();
    bytes[30] ^= 1; // one single bit
    fs::write(&table, bytes).unwrap();
    let store = Store::open(&folder, TINY).unwrap();
    assert!(format!("{:#}", store.get(&key).unwrap_err()).contains("damaged"));
}

#[test]
fn deleted_things_really_disappear() {
    let folder = tempdir().unwrap();
    let mut store = Store::open(&folder, TINY).unwrap();
    for round in 0..30 {
        for i in 0..20 {
            store.put(format!("{i}").as_bytes(), &[round; 100]).unwrap();
        }
    }
    for i in 0..20 {
        store.delete(format!("{i}").as_bytes()).unwrap();
    }
    for _ in 0..200 {
        store.put(b"one", &[1; 100]).unwrap();
    }
    assert_eq!(all(&store).len(), 1);
    let bytes: u64 = fs::read_dir(&folder)
        .unwrap()
        .map(|f| f.unwrap().metadata().unwrap().len())
        .sum();
    assert!(bytes < 10_000, "{bytes} bytes for one entry");
}

#[test]
fn leftovers_of_a_crash_are_removed() {
    let folder = tempdir().unwrap();
    Store::open(&folder, TINY)
        .unwrap()
        .put(b"tea", b"1")
        .unwrap();
    fs::write(folder.path().join("99.table"), "half a tab").unwrap();
    fs::write(folder.path().join("list.new"), "99").unwrap();
    assert_eq!(all(&Store::open(&folder, TINY).unwrap()).len(), 1);
    assert!(!folder.path().join("99.table").exists());
}

/// The program dies after a flush, before the merge that was due. The next start finds too many tables.
#[test]
fn a_merge_that_comes_late_forgets_nothing() {
    let folder = tempdir().unwrap();
    let many = Options {
        memory: 200,
        tables: 100,
    };
    let mut store = Store::open(&folder, many).unwrap();
    for i in 0..20 {
        store
            .put(format!("old{i}").as_bytes(), &[b'v'; 100])
            .unwrap();
    }
    assert!(store.files() > 2);
    drop(store);

    let mut store = Store::open(
        &folder,
        Options {
            memory: 1 << 20,
            tables: 2,
        },
    )
    .unwrap();
    store.put(b"latte", b"470").unwrap(); // merges, although the memory is not empty
    assert_eq!(store.files(), 1);
    drop(store);
    let store = Store::open(&folder, TINY).unwrap();
    assert_eq!(store.get(b"latte").unwrap(), Some(b"470".to_vec()));
    assert_eq!(all(&store).len(), 21);
}

#[test]
fn only_one_at_a_time() {
    let folder = tempdir().unwrap();
    let _first = Store::open(&folder, TINY).unwrap();
    assert!(Store::open(&folder, TINY).is_err());
}
