//! Translates the kernel part and puts it into OUT_DIR.
use aya_build::{Package, Toolchain, build_ebpf};

fn main() -> anyhow::Result<()> {
    let root_dir = concat!(env!("CARGO_MANIFEST_DIR"), "/../names-ebpf");
    let package = Package {
        name: "names-ebpf",
        root_dir,
        ..Default::default()
    };
    build_ebpf([package], Toolchain::default())
}
