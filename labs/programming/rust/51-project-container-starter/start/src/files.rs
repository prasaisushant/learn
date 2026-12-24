//! The file system of the container.

use std::path::Path;

/// Afterwards, `/` is the image, with an empty layer above it for all changes.
pub fn prepare(image: &Path, folder: &Path) -> anyhow::Result<()> {
    // TODO: FIRST `unshare(CLONE_NEWNS)`, and make all mounts private. Then the layers, /proc, /dev, /tmp, pivot_root.
    let _ = (image, folder);
    anyhow::bail!("files::prepare is still missing")
}
