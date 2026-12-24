# A host for filters

A filter is a small WebAssembly module that changes a text. It has no imports, so it can only calculate. The finished filters are in `plugins/`. Each one exports:

- `memory`: its memory
- `buffer() -> u32`: the position at which the host may put the text (up to 4,096 bytes)
- `filter(length: u32) -> u64`: changes the text. The answer contains two numbers: the **position** of the new text in the upper 32 bits, its **length** in the lower ones.

Write `Filter::apply` in `src/lib.rs`:

1. A new `Store` for each call. Instantiate the module with an empty `Linker`.
2. Fetch the exports: `instance.get_memory(...)` and `instance.get_typed_func::<u32, u64>(...)`.
3. Call `buffer`, write the text with `memory.write`, call `filter`.
4. Take the two numbers apart, and read the text with `memory.data(&store)`. The numbers come from a stranger: `.get(start..end)`, not `[start..end]`.
5. The limits: `consume_fuel` and `set_fuel` against endless loops, `StoreLimitsBuilder` and `store.limiter` for at most 2 MB of memory.

`./check.sh` builds the filters and runs the tests. (The first time, it takes one to two minutes: Wasmtime contains a compiler.)
