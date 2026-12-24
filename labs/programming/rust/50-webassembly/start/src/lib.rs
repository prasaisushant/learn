//! Runs filters: WebAssembly modules that change a text.

use std::path::Path;
use wasmtime::{Engine, Module};

pub struct Filter {
    engine: Engine,
    module: Module,
}

impl Filter {
    pub fn load(path: impl AsRef<Path>) -> wasmtime::Result<Self> {
        let engine = Engine::default(); // TODO: later with a `Config` for the fuel
        let module = Module::from_file(&engine, path)?;
        Ok(Filter { engine, module })
    }

    /// Lets the filter change the text. Each call gets a fresh instance.
    pub fn apply(&self, text: &str) -> wasmtime::Result<String> {
        let _ = (text, &self.engine, &self.module);
        wasmtime::bail!("TODO")
    }
}
