---
title: WebAssembly
description: One small program for the browser, the server and as a plugin. How the sandbox works, wasm-bindgen for JavaScript, WASI on the command line, and a safe plugin system with Wasmtime and components.
sidebar:
  label: WebAssembly
  order: 50
---

*Tested with Rust 1.100.1 (edition 2024), wasm-bindgen 0.2, Wasmtime 52, wit-bindgen 0.64 and Node.js 22 on Ubuntu 24.04. Time: about 100 minutes with the lab.*

```story
The forty other cafés all want something different. The one in the old mill gives every tenth guest a discount. The one at the harbour only when it rains. The one at the university only until eleven o'clock.
"If I build all this in, I will do nothing else any more", says Lena.
"Then let them write it themselves", says Ben. "And we let their programs run in ours."
Lena turns pale. "Foreign programs. In our cash desk. With access to **everything**?"
"No", says Emil from behind. "In a box. Without windows. With a flap for letters. They get in what you put in, and out comes a number. And if somebody inside begins to dig a tunnel, we switch the light off."
```

```guess
? A WebAssembly program wants to read a file. The person who starts it has permitted nothing. What happens?
- It reads the file, because it runs with the rights of the user
- The operating system asks
+ It has no means at all to even express this wish
! An ordinary program can write every slip to the kernel. A Wasm program has no such window. It can calculate, and it can call the functions that the host has handed in. If nobody handed in "read a file", this does not exist for it.
```

## The basics first

### One language for all processors

A normal compiler translates for **one** kind of processor. **WebAssembly** (short: **Wasm**) is machine code for a processor that does not exist. It is simple and strictly defined. Wherever it is to run, somebody translates it quickly into the real one.

It was built for the browser, in 2017. Meanwhile it runs on servers, in databases, in proxies, in cars.

```cards
internet | In the browser | Heavy calculation that would be too slow in JavaScript: Figma, Google Earth, video editing.
box | As a plugin | Foreign code inside your program, locked in: Envoy, Zed, Shopify.
server | On the server | Small functions that start in less than a millisecond: Cloudflare, Fastly.
```

Rust is the favourite language for it: no garbage collector, no runtime, so the files are small.

### The smallest box

```bash
cargo new --lib smallest -q
cd smallest
printf '\n[lib]\ncrate-type = ["cdylib"]\n\n[profile.release]\nopt-level = "s"\nlto = true\nstrip = true\n' >> Cargo.toml
```

```rust title="src/lib.rs"
/// The price for several cups. From five on, one is free.
#[unsafe(no_mangle)]
pub extern "C" fn price(cups: u32, cents: u32) -> u32 {
    let free = u32::from(cups >= 5);
    (cups - free) * cents
}
```

The target `wasm32-unknown-unknown` means: this imaginary processor, no operating system. `wasm-tools print` (`cargo install wasm-tools`) shows the result in text form:

```bash
rustup target add wasm32-unknown-unknown 2> /dev/null
cargo build -q --release --target wasm32-unknown-unknown
ls -l target/wasm32-unknown-unknown/release/smallest.wasm | awk '{print $5 " bytes"}'
wasm-tools print target/wasm32-unknown-unknown/release/smallest.wasm
```

```text title="Example run"
70 bytes
(module
  (type (;0;) (func (param i32 i32) (result i32)))
  (table (;0;) 1 1 funcref)
  (memory (;0;) 16)
  (export "memory" (memory 0))
  (export "price" (func 0))
  (func (;0;) (type 0) (param i32 i32) (result i32)
    local.get 0
    local.get 0
    i32.const 4
    i32.gt_u
    i32.sub
    local.get 1
    i32.mul
  )
)
```

You recognise everything: the parameters, `i32.const 4`, comparing, multiplying, and at the end the list of what is exported. There is **no** `import`. So this module can only calculate.

Now we let it run in Node.js. In the browser it would be the same lines:

```bash
node -e '
const file = require("fs").readFileSync("target/wasm32-unknown-unknown/release/smallest.wasm");
WebAssembly.instantiate(file).then(({ instance }) => {
  console.log(instance.exports.price(5, 380), "cents");
});'
cd ..
```

```text
1520 cents
```

### Only numbers go through the flap

A Wasm function knows only four types: whole numbers and decimal numbers with 32 and 64 bits. No text, no lists. How does "Latte" get in?

Each module has a **memory**: one single long row of bytes. The host can look into it. So one writes the text into the memory of the module, and passes on **where** it is and how long it is. You know this from [C](/programming/rust/45-working-with-c/). And like there, nobody wants to do this by hand. So there are tools that write this code.

:::tip[First visit?]
Read up to "In the browser", and try the example with Bruna. The plugin system in the worked example is the part that interests developers of servers and tools the most.
:::

## Why this matters

Firefox contains dozens of libraries in C and C++: for fonts, for spell checking, for sound. Each one reads data from the internet. One memory error in one of them, and a web page takes over the browser. You remember the picture on the page before last.

In December 2021, Firefox 95 brought a surprising solution, called **RLBox**: five of these libraries are first translated to WebAssembly, and then from there to ordinary machine code. This way round takes something away from them: they can reach only their own memory. If there is a hole in the font library, the attacker owns the font library. And nothing else.

Nobody had to write these libraries again. Their cage was built around them.

## Objectives

After this page you can:

- explain what a Wasm module can do, and what it can't
- call Rust from JavaScript, with texts and structs
- run programs with WASI, and give them rights one by one
- build a plugin system in which foreign code is limited in time, memory and rights
- decide between Wasm, a container and a process

## Prerequisites

- [Working with C](/programming/rust/45-working-with-c/) and [Without an operating system](/programming/rust/49-embedded/)
- [Interface design](/programming/rust/26-interface-design/), for the plugins

## Mental model

```scene
title The box without windows
host server 5,0.8 "Host" "browser, Wasmtime"
flap shield 40,0.8 "Flap" "imports, exports"
mod box 75,0.8 "Module" "your Rust"
mem chip 100,0.8 "Memory" "one row of bytes"
os gear 5,2.3 "Files, network" ""
host -- flap
flap -- mod
mod -- mem
host -- os
step The host loads the module and checks it completely. Then it translates it into machine code. | host>flap>mod "load" blue | mod
step It hands in the functions that it wants to allow. Here only one: log. | host>flap "log" orange | flap
step It calls an exported function. The module calculates with its own memory. It can't leave it: every address is checked. | host>flap>mod>mem "discount(order)" green | mod
step The module calls log. Now the host decides what this means. | mod>flap>host "log" purple | host
step To files and network there is no way from the module. Not a forbidden one: none at all. | os>host "only the host" gray | os
```

## In depth

### In the browser: wasm-bindgen

`wasm-bindgen` writes the code for texts and structs on both sides. We take the crate `brain` from the page before, without changing a line of it. Here we use a shortened copy:

```bash
cargo new --lib brain -q
cat > brain/src/lib.rs << 'END'
#![no_std]

/// What Bruna has made so far. Knows nothing about browsers.
#[derive(Default)]
pub struct Bruna {
    pub cups: u32,
    pub water_ml: u32,
}

impl Bruna {
    pub fn brew(&mut self, drink: &str) -> Result<u32, &'static str> {
        let need = match drink {
            "Latte" => 60,
            "Tea" => 250,
            _ => return Err("this drink is unknown"),
        };
        self.water_ml = self.water_ml.checked_sub(need).ok_or("please refill the water")?;
        self.cups += 1;
        Ok(self.cups)
    }
}
END
cargo new --lib web -q
cd web
cargo add wasm-bindgen -q
cargo add brain --path ../brain -q
printf '\n[lib]\ncrate-type = ["cdylib"]\n\n[profile.release]\nopt-level = "s"\nlto = true\n' >> Cargo.toml
```

```rust title="src/lib.rs"
use wasm_bindgen::prelude::*;

/// Bruna for JavaScript: a thin shell around the crate `brain`.
#[wasm_bindgen]
pub struct Machine {
    inner: brain::Bruna,
}

#[wasm_bindgen]
impl Machine {
    #[wasm_bindgen(constructor)]
    pub fn new(water_ml: u32) -> Machine {
        Machine { inner: brain::Bruna { water_ml, ..Default::default() } }
    }

    /// Gives back the text for the display. An `Err` becomes an exception in JavaScript.
    pub fn brew(&mut self, drink: &str) -> Result<String, JsError> {
        let cups = self.inner.brew(drink).map_err(JsError::new)?;
        Ok(format!("cup number {cups}: {drink}"))
    }

    #[wasm_bindgen(getter)]
    pub fn water(&self) -> u32 {
        self.inner.water_ml
    }
}
```

```bash
cargo build -q --release --target wasm32-unknown-unknown
wasm-bindgen --target nodejs --out-dir pkg target/wasm32-unknown-unknown/release/web.wasm
ls pkg
cat > try.js << 'END'
const { Machine } = require("./pkg/web.js");
const bruna = new Machine(300);
console.log(bruna.brew("Latte"), "| water left:", bruna.water);
try {
  bruna.brew("Tea");
} catch (e) {
  console.log("exception:", e.message);
}
END
node try.js
cd ..
```

```text
web.d.ts
web.js
web_bg.wasm
web_bg.wasm.d.ts
cup number 1: Latte | water left: 240
exception: please refill the water
```

- `web_bg.wasm` is the module, `web.js` the translator, `web.d.ts` the types for TypeScript.
- For the browser, take `--target web`. Then a page needs only this:

```html
<script type="module">
  import init, { Machine } from "./pkg/web.js";
  await init();                          // loads the .wasm file
  const bruna = new Machine(300);
  document.querySelector("#display").textContent = bruna.brew("Latte");
</script>
```

- `wasm-pack` is a comfortable frame around it, with tests in a real browser and publishing to npm. Whole web surfaces in Rust are built with **Leptos**, **Dioxus** or **Yew**.

When is it worth it? With heavy **calculation**. Each trip through the flap costs something, and the page itself (buttons, texts) belongs to JavaScript anyway. A program that mainly changes a page does not become quicker with Wasm.

### On the command line: WASI

Outside the browser, programs need a clock, files, an output. **WASI** is an agreed collection of such imports. Your ordinary program with `std` is simply translated for another target:

```bash
cargo new reader -q
cd reader
cat > src/main.rs << 'END'
fn main() {
    println!("arguments: {:?}", std::env::args().skip(1).collect::<Vec<_>>());
    match std::fs::read_to_string("menu.txt") {
        Ok(text) => println!("menu: {}", text.trim()),
        Err(e) => println!("menu: {e}"),
    }
}
END
echo "Tea, Latte" > menu.txt
rustup target add wasm32-wasip2 2> /dev/null
cargo build -q --release --target wasm32-wasip2
echo "--- without rights:"
wasmtime run target/wasm32-wasip2/release/reader.wasm hello
echo "--- with this folder, and nothing else:"
wasmtime run --dir . target/wasm32-wasip2/release/reader.wasm hello
cd ..
```

```text
--- without rights:
arguments: ["hello"]
menu: No such file or directory (os error 44)
--- with this folder, and nothing else:
arguments: ["hello"]
menu: Tea, Latte
```

The same file runs on Linux, Mac and Windows, on ARM and x86. And it can do only what you permit on the command line. Imagine this for every little tool that you have ever loaded from the internet.

(Everything that is not agreed in WASI does not exist: no `fork`, no signals, threads only with restrictions.)

### Limiting time and memory

The box takes away the rights. But two things can still be misused: computing time (`loop {}`) and memory. For both, Wasmtime has a tap:

| Limit | How |
| --- | --- |
| **Fuel** | Each instruction uses up a little. When the tank is empty, it stops. Exact, always the same, somewhat slower |
| **Epochs** | A clock of the host ticks. Whoever is still running after n ticks is stopped. Quicker, less exact |
| **StoreLimits** | Maximum of memory, tables, instances |

You will see both in the worked example.

### Components: more than numbers

The newer standard is called the **component model**. The interface stands in a file of its own, in the language **WIT**. It knows texts, lists, records, `result`, and it does not matter in which language the two sides are written. The tools generate the code out of it.

```bash
mkdir -p plugins/wit
cd plugins
cat > wit/plugin.wit << 'END'
package cafe:discounts@1.0.0;

world plugin {
    record order {
        drink: string,
        cups: u32,
        cents: u32,
    }

    /// What the host offers. Nothing else exists.
    import log: func(text: string);

    /// What every plugin must have: the discount in cents, or a reason why it is not possible.
    export discount: func(order: order) -> result<u32, string>;
}
END
```

This file is the contract. You could send it by mail to the forty cafés.

## Worked example

Three plugins: an honest one, one that never ends, and one that wants all the memory. All are the same crate with different features, so that it stays short:

```bash
cargo new --lib guest -q
cd guest
cargo add wit-bindgen -q
cat >> Cargo.toml << 'END'

[lib]
crate-type = ["cdylib"]

[features]
endless = []
greedy = []

[profile.release]
opt-level = "s"
lto = true
strip = true
END
```

```rust title="src/lib.rs"
wit_bindgen::generate!({ path: "../wit" });

struct Mill;

impl Guest for Mill {
    /// The old mill: from three cups on, one tenth less.
    fn discount(order: Order) -> Result<u32, String> {
        if cfg!(feature = "endless") {
            loop {
                std::hint::black_box(0);
            }
        }
        if cfg!(feature = "greedy") {
            let mut hoard = Vec::new();
            loop {
                hoard.push(vec![1_u8; 1024 * 1024]);
            }
        }
        if order.cups == 0 {
            return Err("an order without cups".into());
        }
        log(&format!("{} x {}", order.cups, order.drink));
        Ok(if order.cups >= 3 { order.cents / 10 } else { 0 })
    }
}

export!(Mill);
```

`cargo build` makes a simple module. `wasm-tools component new` turns it into a component, with the description from the WIT file:

```bash
for kind in honest endless greedy; do
  feature=$(test $kind = honest || echo "--features $kind")
  cargo build -q --release --target wasm32-unknown-unknown $feature
  wasm-tools component new target/wasm32-unknown-unknown/release/guest.wasm -o ../$kind.wasm
done
cd ..
ls -l *.wasm | awk '{print $5, $9}'
wasm-tools component wit honest.wasm | grep -E 'import|export'
```

```text title="Example run"
15029 endless.wasm
15566 greedy.wasm
18651 honest.wasm
  import log: func(text: string);
  export discount: func(order: order) -> result<u32, string>;
```

And now the host. (Wasmtime contains a complete compiler. So the first build takes one to two minutes.)

```bash
cargo new host -q
cd host
cargo add wasmtime --no-default-features --features std,runtime,cranelift,component-model -q
```

```rust title="src/main.rs"
use std::time::Instant;
use wasmtime::component::{Component, HasSelf, Linker, bindgen};
use wasmtime::{Config, Engine, Result, Store, StoreLimits, StoreLimitsBuilder, ensure, format_err};

bindgen!({ path: "../wit" });

/// Everything that the host knows about one running plugin.
struct Box_ {
    name: String,
    limits: StoreLimits,
}

/// The imports from the contract.
impl PluginImports for Box_ {
    fn log(&mut self, text: String) {
        println!("  [{}] {text}", self.name);
    }
}

struct Plugins {
    engine: Engine,
    linker: Linker<Box_>,
}

impl Plugins {
    fn new() -> Result<Self> {
        let mut config = Config::new();
        config.consume_fuel(true);
        let engine = Engine::new(&config)?;
        let mut linker = Linker::new(&engine);
        Plugin::add_to_linker::<_, HasSelf<_>>(&mut linker, |state| state)?;
        Ok(Plugins { engine, linker })
    }

    /// Asks a plugin. Each call gets a fresh box: no memory of the last time, no traces.
    fn discount(&self, name: &str, plugin: &Component, order: &Order) -> Result<u32> {
        let limits = StoreLimitsBuilder::new().memory_size(10 * 1024 * 1024).trap_on_grow_failure(true).build();
        let mut store = Store::new(&self.engine, Box_ { name: name.into(), limits });
        store.limiter(|state| &mut state.limits);
        store.set_fuel(10_000_000)?;

        let instance = Plugin::instantiate(&mut store, plugin, &self.linker)?;
        let answer = instance.call_discount(&mut store, order)?;
        let discount = answer.map_err(|reason| format_err!("refused: {reason}"))?;
        // Never believe a plugin blindly.
        ensure!(discount <= order.cents, "a discount of {discount} is more than the price");
        Ok(discount)
    }
}

fn main() -> Result<()> {
    let plugins = Plugins::new()?;
    let order = |cups| Order { drink: "Latte".into(), cups, cents: cups * 380 };
    for (name, cups) in [("honest", 3), ("honest", 0), ("endless", 3), ("greedy", 3)] {
        let component = Component::from_file(&plugins.engine, format!("../{name}.wasm"))?;
        match plugins.discount(name, &component, &order(cups)) {
            Ok(discount) => println!("{name}: {discount} cents off"),
            Err(e) => println!("{name}: no discount ({})", e.root_cause()),
        }
    }

    let component = Component::from_file(&plugins.engine, "../honest.wasm")?;
    let start = Instant::now();
    for _ in 0..1_000 {
        plugins.discount("quiet", &component, &order(0)).unwrap_err();
    }
    eprintln!("one fresh box and one call: {} µs", start.elapsed().as_micros() / 1_000);
    Ok(())
}
```

```bash
cargo run -q --release
cd ../..
```

```text title="Example run"
  [honest] 3 x Latte
honest: 114 cents off
honest: no discount (refused: an order without cups)
endless: no discount (wasm trap: all fuel consumed by WebAssembly)
greedy: no discount (forcing trap when growing memory to 11206656 bytes)
one fresh box and one call: 25 µs
```

Look at what is happening here:

1. The endless one and the greedy one were stopped, and **the host simply goes on**. No thread hangs, no process has died.
2. Every call gets a **new box**. It takes only some microseconds. A container would need half a second, a process about a millisecond.
3. The host checks the **result**, too. The box protects against break-ins, not against nonsense. A discount of 5,000 cents on a coffee would be a valid `u32`.
4. The contract is a file. The harbour could write its plugin in Go, Python or C.

**What you should remember:** A Wasm module can do nothing but calculate and call what the host hands in. For texts and records, generate the code. Limit time and memory, and never trust the answer blindly.

## Demo lab

1. `./50-webassembly/setup.sh`, then `cd ~/rust-labs/50-webassembly`. You need the target `wasm32-unknown-unknown`.
2. You build a host for **filters**: plugins that change a text (the menu of a café). Here with a simple module and without tools, so that you do the thing with the memory by hand once.
3. The plugins are finished in `plugins/`. In `src/lib.rs`, you write the host: put the text into the memory of the module, call, read the answer.
4. Then the limits: fuel, memory, and an answer that points outside of the memory.
5. `./check.sh` builds the plugins and runs the tests.
6. Compare with the solution, then `./50-webassembly/teardown.sh`.

## Exercises

**Recall**

1. Which types can a Wasm function (without components) take?
2. What is WASI?
3. What do `imports` and `exports` mean, seen from the module?

**Apply**

4. Which target do you take for (a) the browser, (b) a command line tool, (c) a chip?
5. Extend the WIT file by a function that gives the plugin the current temperature outside.
6. How do you find out which imports a foreign `.wasm` file demands, before you run it?

**Troubleshoot**

7. `std::time::Instant::now()` panics in the browser. Why?
8. Your `.wasm` file for the website has 4 MB. Name three measures.
9. `unknown import: 'wasi:cli/stdout' has not been defined`. What does it mean?

**Design**

10. Customers are to run their own code on your server. Compare Wasm, containers and processes.
11. The endless plugin uses up its fuel, but it was called 100 times per second. What do you add?
12. A colleague wants to write the whole website again in Rust and Wasm, "because it is quicker". What do you say?

<details>
<summary>Solutions</summary>

1. `i32`, `i64`, `f32`, `f64`. (And, in newer versions, `v128` and references.) Everything else goes through the memory.
2. An agreed collection of imports for programs outside the browser: files, clock, random numbers, network. The host decides about each one.
3. Imports: functions that the module needs from the host. Exports: functions (and memory) that it offers to the host.
4. (a) `wasm32-unknown-unknown`, (b) `wasm32-wasip2`, (c) `thumbv7m-none-eabi`, that has nothing to do with Wasm.
5. `import outside-temperature: func() -> s32;`. In the host: `fn outside_temperature(&mut self) -> i32`.
6. `wasm-tools print file.wasm | grep import`, for a component `wasm-tools component wit file.wasm`.
7. `wasm32-unknown-unknown` has no clock. Nobody has handed one in. The crate `web-time` takes the one of the browser.
8. `opt-level = "s"` or `"z"`, `lto`, `codegen-units = 1`. `wasm-opt -Os`. Avoid `format!` and large dependencies. And let the web server compress it.
9. The plugin was built for WASI, but the host does not offer it. Either build it without WASI, or hand in exactly these functions.
10. Wasm: microseconds, few rights, but only what can be translated to it. Containers: any program, but a common kernel, and hundreds of milliseconds. Process with limits: in between. For complete strangers often two walls, one behind the other.
11. An upper limit per plugin and minute. And whoever exceeds the limit several times is switched off, with a message to the author.
12. Measure first where the time goes. Mostly it is network and pictures. For heavy calculation: yes, this one part.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./50-webassembly/break.sh`, then `~/rust-labs/50-webassembly-broken`.

**The message:** "One café has uploaded a strange filter. Since then, our whole service crashes, not only the filter. And another one makes it hang."

<details>
<summary>Solution</summary>

1. `./check.sh` shows two failures. The first one is a panic in the **host**: `range start index ... out of range`. The plugin has given back a position and a length that point outside of its memory, and the host has believed it, with `memory.data(&store)[start..start + length]`. Repair: `.get(start..end)`, with `checked_add`, and an `Err` if it does not fit. Everything that comes out of the box is foreign data.
2. The second one hangs: `set_fuel` is there, but with `u64::MAX`, "because the first test was too tight". So the tank is practically infinite. Repair: a sensible number.
3. Lesson: the box protects the host from the module. But it does not protect the host from its own trust.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What can a Wasm module do without imports?
- Read files
- Look at the clock
+ Calculate with its own memory, nothing else
! It has no window to the operating system.

? How does a text get into a simple Wasm module?
+ The host writes it into the memory of the module and passes on position and length
- As a parameter of the type string
- Through a file
! Only numbers go through the flap.

? Which crate connects Rust with JavaScript?
= wasm-bindgen | wasm_bindgen
! It writes the code for texts and structs on both sides.

? What is the name of the agreed imports for programs outside the browser?
= WASI
! Files, clock, random numbers. The host decides about each one.

? A plugin contains an endless loop. What helps?
- Nothing, the thread is lost
+ Fuel or epochs
- A smaller memory
! Fuel counts instructions, epochs are ticks of a clock.

? In which language is the interface of a component written?
= WIT
! From it, both sides generate their code.

? What must the host do with the answer of a plugin?
- Nothing, the box is safe
+ Check it like any foreign data
- Encrypt it
! A discount that is larger than the price would be a valid number.

? Which target does cargo need for a module for the browser?
= wasm32-unknown-unknown
! There is no clock and no file system there.

? When does Wasm make a website quicker?
- Always
+ With heavy calculation
- When loading pictures
! Every trip between JavaScript and Wasm costs something.

? How does Firefox use Wasm for old C libraries?
- It shows them in a window
+ It locks them in, so that an error in them can't reach the rest
- It translates them to JavaScript
! RLBox, since Firefox 95.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| Many small calls through the flap | Slower than JavaScript | One large call |
| `Instant::now()`, threads, files in the browser | Panic | `web-time`, Web Workers, `fetch` |
| No limit for time and memory | The host hangs | Fuel, `StoreLimits` |
| One box for all customers | One sees the traces of the other | A new `Store` for each call |
| Hand in all of WASI "for simplicity" | The box has windows again | Only what is needed |

## In production

- Translate components in advance (`Engine::precompile_component`), and store the result. Then only the start remains.
- Version the contract (`@1.0.0`), and keep the old one for a while. The plugins belong to other people.
- Kubernetes can start Wasm modules like containers (runwasi, SpinKube). Interesting for many small functions, not a replacement for ordinary services.
- Even a sandbox has errors. For really hostile code: an additional process with few rights around it.

## The same idea in other languages

| | Rust | [Go](/programming/go/) | Python | C, C++ |
| --- | --- | --- | --- | --- |
| Smallest module | Under 1 KB | About 2 MB (TinyGo: about 10 KB) | The interpreter, about 10 MB | Under 1 KB |
| For the browser | wasm-bindgen | `GOOS=js` | Pyodide | Emscripten |
| Hosts in this language | Wasmtime, Wasmer | wazero | wasmtime-py | WAMR, WasmEdge |

Languages with a garbage collector have to bring it along, or use the newer extension that the host offers. That is why modules in Rust, C and Zig are so small.

## Oral questions

1. Why can't a Wasm module break out of its memory? (See [Mental model](#mental-model), [The smallest box](#the-smallest-box).)
2. How do text and records get from one side to the other? ([Only numbers](#only-numbers-go-through-the-flap), [Components](#components-more-than-numbers))
3. Compare the rights of an ordinary program with those of a WASI program. ([WASI](#on-the-command-line-wasi))
4. How do you build a safe plugin system? ([Worked example](#worked-example))
5. When is Wasm the wrong choice? ([In the browser](#in-the-browser-wasm-bindgen), Exercises 10 and 12)

## Primary sources

- [webassembly.org](https://webassembly.org/) and the [specification](https://webassembly.github.io/spec/core/)
- [The wasm-bindgen Guide](https://wasm-bindgen.github.io/wasm-bindgen/)
- [Wasmtime](https://docs.wasmtime.dev/) and [The Component Model](https://component-model.bytecodealliance.org/)
- [Mozilla Hacks: WebAssembly and Back Again, sandboxing in Firefox 95](https://hacks.mozilla.org/2021/12/webassembly-and-back-again-fine-grained-sandboxing-in-firefox-95/)

```next
win You can lock foreign code in a box, and it does not even know that there is an outside. And the same Bruna runs in the machine and on the website.
hook Now there is only one box left whose lid you have never lifted, although you have been using it since stage 6: the container. "Docker is certainly a hundred thousand lines", says Zoë. "The heart of it", says Emil, "is about a hundred". You have an afternoon.
/programming/rust/51-project-container-starter/ | Project: a container starter
```
