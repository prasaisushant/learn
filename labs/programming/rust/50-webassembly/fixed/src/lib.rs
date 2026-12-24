//! Runs filters: WebAssembly modules that change a text.

use std::path::Path;
use wasmtime::error::Context;
use wasmtime::{Config, Engine, Linker, Module, Store, StoreLimits, StoreLimitsBuilder, ensure};

/// About so many instructions a filter may use.
const FUEL: u64 = 10_000_000;
/// So much memory it may have.
const MEMORY: usize = 2 * 1024 * 1024;

pub struct Filter {
    engine: Engine,
    module: Module,
}

impl Filter {
    pub fn load(path: impl AsRef<Path>) -> wasmtime::Result<Self> {
        let mut config = Config::new();
        config.consume_fuel(true);
        let engine = Engine::new(&config)?;
        let module = Module::from_file(&engine, path)?;
        Ok(Filter { engine, module })
    }

    /// Lets the filter change the text. Each call gets a fresh instance.
    pub fn apply(&self, text: &str) -> wasmtime::Result<String> {
        let limits = StoreLimitsBuilder::new().memory_size(MEMORY).build();
        let mut store: Store<StoreLimits> = Store::new(&self.engine, limits);
        store.limiter(|limits| limits);
        store.set_fuel(FUEL)?;

        // No imports: the filter can only calculate.
        let instance = Linker::new(&self.engine).instantiate(&mut store, &self.module)?;
        let memory = instance
            .get_memory(&mut store, "memory")
            .context("the filter exports no memory")?;
        let buffer = instance.get_typed_func::<(), u32>(&mut store, "buffer")?;
        let filter = instance.get_typed_func::<u32, u64>(&mut store, "filter")?;

        let place = buffer.call(&mut store, ())?;
        memory.write(&mut store, place as usize, text.as_bytes())?;
        let answer = filter.call(&mut store, u32::try_from(text.len())?)?;

        // The answer is foreign data: check it before we go into the memory with it.
        let start = usize::try_from(answer >> 32)?;
        let length = answer as u32 as usize;
        let end = start
            .checked_add(length)
            .context("the answer is too long")?;
        let bytes = memory
            .data(&store)
            .get(start..end)
            .context("the answer lies outside of the memory")?;
        ensure!(length <= 4096, "the answer is too long");
        Ok(std::str::from_utf8(bytes)?.to_string())
    }
}
