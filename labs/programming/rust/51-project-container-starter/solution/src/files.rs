//! The file system of the container.

use anyhow::Context;
use nix::mount::{MntFlags, MsFlags, mount, umount2};
use nix::sched::{CloneFlags, unshare};
use nix::unistd::{chdir, pivot_root};
use std::path::{Path, PathBuf};

/// Afterwards, `/` is the image, with an empty layer above it for all changes.
pub fn prepare(image: &Path, folder: &Path) -> anyhow::Result<()> {
    // A view of the mounted file systems of our own. And what we mount must not be seen outside.
    unshare(CloneFlags::CLONE_NEWNS)?;
    mount(
        None::<&str>,
        "/",
        None::<&str>,
        MsFlags::MS_REC | MsFlags::MS_PRIVATE,
        None::<&str>,
    )?;

    let root = layers(image, folder).context("the layers can't be put together")?;
    furnish(&root).context("the file system can't be furnished")?;
    change_root(&root).context("the root can't be changed")
}

/// Below the image, above it a layer in memory. It disappears together with our namespace.
fn layers(image: &Path, folder: &Path) -> anyhow::Result<PathBuf> {
    mount(
        Some("mug"),
        folder,
        Some("tmpfs"),
        MsFlags::empty(),
        Some("mode=0755"),
    )?;
    let [changes, work, root] = ["changes", "work", "root"].map(|name| folder.join(name));
    for path in [&changes, &work, &root] {
        std::fs::create_dir(path)?;
    }
    let options = format!(
        "lowerdir={},upperdir={},workdir={}",
        image.display(),
        changes.display(),
        work.display()
    );
    mount(
        Some("mug"),
        &root,
        Some("overlay"),
        MsFlags::empty(),
        Some(options.as_str()),
    )?;
    Ok(root)
}

/// What every Linux program expects: /proc, /dev, /tmp.
fn furnish(root: &Path) -> anyhow::Result<()> {
    let closed = MsFlags::MS_NOSUID | MsFlags::MS_NODEV | MsFlags::MS_NOEXEC;
    let folder = |name: &str| -> std::io::Result<_> {
        let path = root.join(name);
        std::fs::create_dir_all(&path)?;
        Ok(path)
    };
    mount(
        Some("proc"),
        &folder("proc")?,
        Some("proc"),
        closed,
        None::<&str>,
    )?;
    mount(
        Some("tmpfs"),
        &folder("tmp")?,
        Some("tmpfs"),
        closed,
        Some("size=64m"),
    )?;
    mount(
        Some("tmpfs"),
        &folder("dev")?,
        Some("tmpfs"),
        MsFlags::MS_NOSUID,
        Some("mode=0755,size=64k"),
    )?;
    for name in ["null", "zero", "full", "random", "urandom", "tty"] {
        // A file as the place, and over it the device from outside.
        let place = root.join("dev").join(name);
        std::fs::File::create(&place)?;
        let device = Path::new("/dev").join(name);
        mount(
            Some(&device),
            &place,
            None::<&str>,
            MsFlags::MS_BIND,
            None::<&str>,
        )?;
    }
    // Contain the memory of the whole computer, and keys. Put an empty file over them.
    for name in ["proc/kcore", "proc/keys", "proc/timer_list"] {
        let path = root.join(name);
        if path.exists() {
            mount(
                Some("/dev/null"),
                &path,
                None::<&str>,
                MsFlags::MS_BIND,
                None::<&str>,
            )?;
        }
    }
    // Whoever writes here changes the whole computer. Read only.
    for name in ["proc/sys", "proc/sysrq-trigger", "proc/irq", "proc/bus"] {
        let path = root.join(name);
        if path.exists() {
            let flags = MsFlags::MS_BIND | MsFlags::MS_REC;
            mount(Some(&path), &path, None::<&str>, flags, None::<&str>)?;
            mount(
                None::<&str>,
                &path,
                None::<&str>,
                flags | MsFlags::MS_REMOUNT | MsFlags::MS_RDONLY,
                None::<&str>,
            )?;
        }
    }
    Ok(())
}

/// Makes `root` the new `/`, and lets go of the old one.
fn change_root(root: &Path) -> anyhow::Result<()> {
    chdir(root)?;
    // Puts the old root exactly over the new one. Then take the upper one away.
    pivot_root(".", ".")?;
    umount2(".", MntFlags::MNT_DETACH)?;
    chdir("/")?;
    Ok(())
}
