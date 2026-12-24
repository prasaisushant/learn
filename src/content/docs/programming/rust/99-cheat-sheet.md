---
title: Rust cheat sheet
description: The most useful lines of all Rust pages, by task. Commands, language, ownership, errors, async, services, performance and complex systems.
sidebar:
  label: Cheat sheet
  order: 99
---

*For Rust 1.100, edition 2024. Each heading links to the page that explains it.*

## [Every day](/programming/rust/01-first-program/)

```text
cargo new NAME                  a new project
cargo check                     only check, quick
cargo run -- ARGS               build and start
cargo test NAME                 only the tests with this in the name
cargo test -- --show-output     show what they print
cargo clippy --all-targets      find unusual and wrong things
cargo fmt                       one look for all
cargo doc --open                documentation of the project and its crates
cargo build --release           optimised, into target/release/
cargo add NAME --features A,B   add a crate
cargo tree -i NAME              who brings this crate?
cargo update -p NAME            renew one crate in the lock file
rustc --explain E0502           explain an error code
rustup update                   a new compiler
```

## [Values](/programming/rust/02-values-and-types/) and [text](/programming/rust/10-strings-and-slices/)

| You want | Write |
| --- | --- |
| Name a value, change it | `let cups = 26;` `let mut cups = 26;` |
| Say the type | `let cups: u32 = 26;` `26_u32` |
| Calculate without surprises | `a.checked_add(b)`, `saturating_sub`, `wrapping_mul` |
| Another type, with a check | `u8::try_from(x)?` |
| Text to number | `"42".trim().parse::<u32>()` |
| Money | whole cents, never `f64` |
| Borrowed, owned text | `&str`, `String` |
| Join | `format!("{a}-{b}")`, `s.push_str("..")`, `list.join(", ")` |
| Take apart | `split(',')`, `split_once('=')`, `split_whitespace()`, `strip_prefix("x")` |
| Length in bytes, in characters | `s.len()`, `s.chars().count()` |
| A part, without a panic | `s.get(0..3)` |

Output: `{x}`, `{x:?}` for programmers, `{x:#?}` over several lines, `{x:>8}` right-aligned, `{x:08.2}` with zeros and two decimals, `{x:#x}` as hexadecimal. `dbg!(x)` shows the place, the name and the value.

## [Ownership](/programming/rust/08-ownership/) and [borrowing](/programming/rust/09-borrowing/)

1. Each value has exactly one owner. When the owner goes, the value is cleared away.
2. At one time: any number of `&T`, **or** one `&mut T`.
3. No reference lives longer than its value.

| As a parameter | When |
| --- | --- |
| `&T`, `&str`, `&[T]` | only look |
| `&mut T` | change |
| `T` | keep, or use up |
| `impl AsRef<Path>`, `impl Into<String>` | be friendly to the caller |

| One owner is not enough | In one thread | Between threads |
| --- | --- | --- |
| Several owners | `Rc<T>` | `Arc<T>` |
| Changing, although shared | `Cell<T>`, `RefCell<T>` | `Mutex<T>`, `RwLock<T>`, atomics |
| Point without owning | `rc::Weak` | `sync::Weak` |

## [The compiler complains](/programming/rust/13-borrow-checker/)

| Code | It says | First idea |
| --- | --- | --- |
| E0382 | used after the move | lend with `&`, or `clone` |
| E0499, E0502 | two loans, one of them for changing | end the first one earlier, or copy the value out |
| E0505, E0506 | moved or changed while lent | change the order |
| E0507 | move out of something borrowed | `take()`, `mem::replace`, `as_ref()`, `clone` |
| E0515, E0597 | reference to something that ends | give back the value itself |
| E0106 | a lifetime is missing | from which input does the result come? |
| E0277 | the type lacks an ability | the message names the trait |
| E0308 | other type expected | `Ok(..)`, `Some(..)`, `?`, `;` too much |
| E0373 | the closure may outlive the variable | `move`, or `thread::scope` |

## [Own types](/programming/rust/11-structs/) and [enums](/programming/rust/14-enums/)

```rust norun
#[derive(Debug, Clone, PartialEq)]
pub struct Order { pub drink: String, pub cents: u32 }

pub enum State { Waiting, Ready { shelf: u8 }, Failed(String) }

impl Order {
    pub fn new(drink: impl Into<String>, cents: u32) -> Self {
        Self { drink: drink.into(), cents }
    }
}

let text = match &state {
    State::Waiting => "please wait".to_string(),
    State::Ready { shelf } if *shelf < 3 => format!("below, {shelf}"),
    State::Ready { shelf } => format!("above, {shelf}"),
    State::Failed(why) => why.clone(),
};
let State::Ready { shelf } = state else { return };
```

| `Option` | |
| --- | --- |
| Value or default | `x.unwrap_or(0)`, `x.unwrap_or_default()` |
| Change, chain | `x.map(f)`, `x.and_then(f)`, `x.filter(f)` |
| Look inside without taking | `x.as_ref()`, `x.as_deref()` |
| Take out, leave `None` | `x.take()` |
| Make a `Result` of it | `x.ok_or("missing")?` |

## [Errors](/programming/rust/15-errors/)

```rust norun
// in a library: thiserror
#[derive(Debug, thiserror::Error)]
pub enum MenuError {
    #[error("cannot read the menu")]
    Read(#[from] std::io::Error),
    #[error("line {line}: no price")]
    NoPrice { line: usize },
}

// in a program: anyhow
use anyhow::{Context, Result, bail};
fn main() -> Result<()> {
    let text = std::fs::read_to_string("menu.txt").context("reading menu.txt")?;
    if text.is_empty() { bail!("the menu is empty"); }
    Ok(())
}
```

## [Collections](/programming/rust/16-collections/) and [iterators](/programming/rust/20-iterators/)

| You want | Write |
| --- | --- |
| Count | `*m.entry(k).or_insert(0) += 1;` |
| Group | `m.entry(k).or_default().push(x);` |
| Sort by a field, downwards | `v.sort_by_key(\|x\| Reverse(x.count))` |
| Sorted by key | `BTreeMap`, `range(10..20)` |
| Queue, largest first | `VecDeque`, `BinaryHeap` |
| Seen already? | `if !seen.insert(x) { .. }` |
| Change, sort out | `.map(..)`, `.filter(..)`, `.filter_map(..)` |
| Collect, stop at the first error | `.collect::<Result<Vec<_>, _>>()?` |
| Pairs, with number, in pieces | `.zip(b)`, `.enumerate()`, `v.chunks(100)`, `v.windows(2)` |
| Own source | `std::iter::from_fn(..)`, `impl Iterator for ..` |

## [Traits](/programming/rust/17-traits/) and [dyn](/programming/rust/18-trait-objects/)

```rust norun
pub trait Printer {
    fn print(&self, text: &str) -> Result<(), PrintError>;
    fn name(&self) -> String { "printer".into() } // a default
}

fn fast(p: &impl Printer) {}            // one version per type
fn same<P: Printer>(a: &P, b: &P) {}    // both of the same type
fn any(p: &dyn Printer) {}              // chosen while running
fn all(p: &[Box<dyn Printer>]) {}       // different types in one list
```

Abilities worth knowing: `Display`, `Default`, `From` (gives `Into`), `TryFrom`, `FromStr` (gives `parse`), `AsRef`, `Deref`, `Drop`, `Iterator`, `Hash` with `Eq`, `Ord`, `Send`, `Sync`.

## [Tests](/programming/rust/24-testing/)

```rust norun
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_empty_order_costs_nothing() {
        assert_eq!(total(&[]), 0);
        assert!(matches!(parse(""), Err(OrderError::Empty)));
    }
}
```

In `tests/`: from outside. `proptest!` for rules, `cargo fuzz` for foreign bytes, `#[tokio::test(start_paused = true)]` for time without waiting.

## [Threads](/programming/rust/28-threads-and-channels/) and [locks](/programming/rust/29-shared-state/)

```rust norun
std::thread::scope(|s| { s.spawn(|| work(&data)); });     // may borrow
let (tx, rx) = std::sync::mpsc::sync_channel(10);         // with a limit
let shared = Arc::new(Mutex::new(HashMap::new()));
let price = shared.lock().unwrap().get("tea").copied();   // the guard ends here
static COUNT: AtomicU64 = AtomicU64::new(0);
COUNT.fetch_add(1, Ordering::Relaxed);                    // only a counter
```

Several locks: always in the same order. Something is "ready": write with `Release`, read with `Acquire`.

## [Async with tokio](/programming/rust/32-tokio/)

| You want | Write |
| --- | --- |
| Several at the same time | `tokio::join!(a, b)`, `try_join!` |
| Its own task, a group | `tokio::spawn(..)`, `JoinSet` |
| Time limit | `timeout(d, f).await` |
| At most n | `Semaphore`, `buffer_unordered(n)` |
| Whoever comes first | `tokio::select! { .. }` |
| Blocking code | `spawn_blocking(\|\| ..).await` |
| Work, answer, newest value, for all | `mpsc`, `oneshot`, `watch`, `broadcast` |
| Stop gracefully | `CancellationToken`, `TaskTracker` |

Never: `std::thread::sleep` in a task, a `std` guard across `.await`, an unbounded channel, a foreign call without a time limit. Always ask: "What if it ends **here**?" ([cancelling](/programming/rust/33-async-in-depth/))

## [Data](/programming/rust/36-data-formats/), [HTTP](/programming/rust/37-http-clients/), [services](/programming/rust/38-web-services/), [databases](/programming/rust/39-databases/)

```rust norun
#[derive(Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Config { port: u16, #[serde(default)] debug: bool }

let client = reqwest::Client::builder().timeout(Duration::from_secs(5)).build()?;   // one for all
let menu: Menu = client.get(url).send().await?.error_for_status()?.json().await?;

async fn create(State(app): State<App>, Json(order): Json<NewOrder>) -> Result<Json<Order>, AppError> { .. }

let row = sqlx::query("UPDATE cakes SET left = left - 1 WHERE id = $1 AND left > 0")
    .bind(id).execute(&pool).await?;
if row.rows_affected() == 0 { return Err(AppError::SoldOut); }
```

## [Command line](/programming/rust/35-command-line-tools/) and [logs](/programming/rust/40-observability/)

```rust norun
#[derive(clap::Parser)]
#[command(version, about)]
struct Args {
    /// The file to read
    file: PathBuf,
    /// How many
    #[arg(short, long, default_value_t = 10, env = "TOP")]
    number: usize,
}

tracing::info!(order = id, cents, "order accepted");      // fields, not sentences
#[tracing::instrument(skip(password), err)]               // a span for each call
```

Results to `stdout`, everything else to `stderr`. Exit code 0 is good, 1 is a failure, 2 is wrong usage. Level: `RUST_LOG=info,sqlx=warn`.

## [Release](/programming/rust/42-building-and-releasing/)

```toml
[profile.release]
lto = "thin"
codegen-units = 1
debug = "line-tables-only"
```

```text
rustup target add x86_64-unknown-linux-musl
cargo build --release --locked --target x86_64-unknown-linux-musl     one file for every Linux
cargo audit                                                           known vulnerabilities
cargo build --timings                                                 where does the build time go?
```

## [Performance](/programming/rust/43-performance/)

1. `--release`? 2. Measure. 3. Take a profile: `perf record -g`, `samply record`. 4. Change one thing. 5. Measure again.

Usual finds: no `BufReader` or `BufWriter`, `clone` in the loop, `String` where `&str` is enough, `contains` in a list instead of a set, memory that is allocated again in each round.

## [unsafe](/programming/rust/44-unsafe-rust/) and [C](/programming/rust/45-working-with-c/)

```rust norun
// SAFETY: why it is right
let first = unsafe { *pointer };

unsafe extern "C" { fn strlen(text: *const c_char) -> usize; }
#[unsafe(no_mangle)]
pub extern "C" fn price(cups: u32) -> u32 { cups * 350 }
```

Small, wrapped in a safe function, private fields, and tested: `cargo +nightly miri test`.

## Complex systems: the sentences to remember

- **[Load balancer](/programming/rust/52-load-balancer/):** pick two at random, take the less busy one. Say no early.
- **[Storage engine](/programming/rust/53-storage-engine/):** first the log, then sync, then "ok". A failed sync is not repeated.
- **[Database server](/programming/rust/54-database-server/):** check the length before you reserve memory. One thread owns everything.
- **[Replicated store](/programming/rust/55-replicated-store/):** what a majority has on disk is certain. Everything else is a rumour.
- **[Job system](/programming/rust/56-job-system/):** jobs are lent out, not given away. Work and receipt in one transaction.
- **[Operator](/programming/rust/57-kubernetes-operator/):** compare the state, don't react to the event. Write only if something has changed.
- **[Large systems](/programming/rust/58-large-systems/):** a limit for every wait, every queue and every repetition. Inside = arrivals × duration.
