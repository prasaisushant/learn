use std::{env, error::Error, path::Path};

fn main() -> Result<(), Box<dyn Error>> {
    println!("cargo::rerun-if-changed=old");
    cc::Build::new()
        .file("old/prices.c")
        .warnings(true)
        .compile("prices");
    bindgen::Builder::default()
        .header("old/prices.h")
        .allowlist_item("prices.*|PRICES.*")
        .generate()?
        .write_to_file(Path::new(&env::var("OUT_DIR")?).join("bindings.rs"))?;
    Ok(())
}
