---
title: "Project: a container starter"
description: Build mug, a small Docker of your own. Namespaces, a layered file system, a budget with cgroups, fewer rights with capabilities and seccomp, step by step in about 450 lines of Rust.
sidebar:
  label: "Project: a container starter"
  order: 51
---

*Tested with Rust 1.100.1 (edition 2024) on Ubuntu 24.04 (kernel 6.18) and in a virtual machine with Ubuntu 26.04 (kernel 7.0). Time: 5 to 7 hours, in several sittings.*

```story
"What **is** a container, actually?" asks Mira. "Everybody here says the word as if I knew it."
Zoë draws a little computer inside a computer. "Wrong", says Emil, and wipes it away. "There is no second computer. There is one process. It only wears a pair of glasses in which it sees something different from the others. And it has a purse with a limit. And somebody has taken the keys away from it."
"That's all?" "That's all. The rest of Docker is a warehouse, a network and a nice command line."
Mira looks at him suspiciously. "Then show me."
```

```guess
? You start a container. How many kernels are running on the computer afterwards?
- One more than before
+ Exactly as many as before: one
- None, the container has replaced it
! That is the difference from a virtual machine. All containers share the kernel of the host. This is why they start within milliseconds, and also why a hole in the kernel concerns them all.
```

## What you build

`mug` starts a program in a small container:

```bash norun
sudo mug run --name bruna --memory 50M --pids 20 image -- sh
```

```mermaid
flowchart TD
  A["mug run"] --> B["cgroup: the purse"]
  B --> C["unshare: the glasses<br/>processes, name, IPC, network"]
  C --> D["starts itself again: mug inside"]
  D --> E["Files: image + empty layer,<br/>/proc, /dev, /tmp, new root"]
  E --> F["Lock: capabilities, no_new_privs, seccomp"]
  F --> G["exec: becomes sh"]
  A -.->|"waits, passes on signals,<br/>tidies up"| G
```

What you practise:

- Namespaces, cgroups and mounts, from [Linux from Rust](/programming/rust/47-linux/)
- A command line with clap ([Command line tools](/programming/rust/35-command-line-tools/)), errors with context ([Errors](/programming/rust/15-errors/))
- `Drop` for things that must be tidied up in every case
- Taking rights away in the right order

There is not a single line of `unsafe` in it.

:::tip[How to work with this page]
Read a step, close the page, and try to write it yourself. Then compare. The finished project is in the lab folder `51-project-container-starter/solution`, a frame with the tests in `start`: `./51-project-container-starter/setup.sh` copies it.

**Work in a virtual machine** if you can. You are root here, and are playing with the file system of the computer. The order "first `unshare`, then `mount`" protects you. If you confuse it, it concerns your own system.
:::

## Why this matters

On 31 January 2024, a hole in `runc` became public. `runc` is the program that really starts the containers below Docker and Kubernetes. The hole got the name "Leaky Vessels" (CVE-2024-21626).

While starting, `runc` had opened a folder of the host, and had forgotten to close it before the program in the container began. A single forgotten number: a file descriptor, often number 7 or 8. An image only had to say "my working folder is `/proc/self/fd/7`". Then the program was standing in the middle of the file system of the host, with root rights.

There were no missing walls. There was a wall with a door that somebody had forgotten. This is what makes container starters so difficult: not the walls, but the order, and everything that is still open from before. Rust closes descriptors with `exec` by itself (`O_CLOEXEC`). The rest remains your job.

## Step 1: an image

An image is nothing but a **folder with files**. (And a description of which program is to be started.) The one of Docker is packed as several archives, one for each layer.

For ours, a single program is enough: `busybox`, a tool with nearly 300 commands in one file. It is statically linked, so it needs no libraries.

```bash
sudo apt-get install -y busybox-static > /dev/null 2>&1
mkdir -p image/bin
cp /bin/busybox image/bin/
for name in $(busybox --list | grep -vx busybox); do ln -s busybox image/bin/$name; done
ls image/bin | wc -l
du -sh image | cut -f1
```

```text title="Example run"
272
2.1M
```

You would like to have a real one? `docker export $(docker create alpine) | tar -x -C image` unpacks one.

## Step 2: the command line

```bash
cargo new mug -q
cd mug
cargo add anyhow caps libc seccompiler signal-hook -q
cargo add clap --features derive -q
cargo add nix --features fs,hostname,mount,process,sched,signal,user -q
```

```rust title="src/main.rs"
//! mug: starts a program in a small container.

mod cgroup;
mod files;
mod inside;
mod lockdown;
mod outside;

use clap::{Args, Parser, Subcommand};
use std::path::PathBuf;
use std::process::ExitCode;

#[derive(Parser)]
#[command(version, about = "Starts a program in a small container")]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Starts a program in a container of its own.
    Run(Run),
    /// The second half: called by `run`, already in the new world.
    #[command(hide = true)]
    Inside(Inside),
}

#[derive(Args)]
pub struct Run {
    /// Name of the container, and of the computer inside.
    #[arg(long, default_value = "mug")]
    name: String,
    /// At most so much memory, for example 50M.
    #[arg(long)]
    memory: Option<String>,
    /// At most so many processes.
    #[arg(long)]
    pids: Option<u32>,
    /// At most so many processors, for example 0.5.
    #[arg(long)]
    cpus: Option<f64>,
    /// Folder with the file system. It is never changed.
    image: PathBuf,
    /// The program and its arguments.
    #[arg(last = true, required = true)]
    program: Vec<String>,
}

#[derive(Args)]
pub struct Inside {
    #[arg(long)]
    name: String,
    /// The cgroup that the program is to belong to.
    #[arg(long)]
    cgroup: Option<PathBuf>,
    image: PathBuf,
    /// An empty folder for putting the file system together.
    folder: PathBuf,
    #[arg(last = true, required = true)]
    program: Vec<String>,
}

fn main() -> ExitCode {
    let result = match Cli::parse().command {
        Command::Run(run) => outside::run(&run),
        Command::Inside(inside) => inside::start(&inside).map(|never| match never {}),
    };
    result.unwrap_or_else(|e| {
        eprintln!("mug: {e:#}");
        ExitCode::from(125) // Like Docker: the starter itself has failed.
    })
}
```

Two commands, although the user sees only one. Why? A process can't move into a new PID namespace **itself**: `unshare(CLONE_NEWPID)` counts only for the children that are born afterwards. So `mug run` prepares everything, and then starts **itself** once more, as `mug inside`. This child has the number 1 in the new world. `runc` does it in the same way (`runc init`).

`Infallible` in the third arm: a type without a single value. `inside::start` never comes back with success, because the process has become another program by then. `match never {}` proves this to the compiler.

## Step 3: glasses

The first half. Read the comments, they are the actual lesson:

```rust title="src/outside.rs"
//! The first half: prepares the new world, and waits outside until the program has ended.

use crate::Run;
use crate::cgroup::Cgroup;
use anyhow::{Context, ensure};
use nix::sched::{CloneFlags, unshare};
use nix::sys::signal::{Signal, kill};
use nix::unistd::Pid;
use signal_hook::consts::{SIGCHLD, SIGHUP, SIGINT, SIGTERM};
use signal_hook::iterator::Signals;
use std::os::unix::process::ExitStatusExt;
use std::path::{Path, PathBuf};
use std::process::{Command, ExitCode};

pub fn run(run: &Run) -> anyhow::Result<ExitCode> {
    ensure!(
        nix::unistd::geteuid().is_root(),
        "please start it with sudo"
    );
    let image = run
        .image
        .canonicalize()
        .with_context(|| format!("no image at {}", run.image.display()))?;
    let id = format!("{}-{}", run.name, std::process::id());
    let cgroup = Cgroup::new(&id, run)?;
    let mut signals = Signals::new([SIGCHLD, SIGTERM, SIGINT, SIGHUP])?;

    // From here on, we have views of our own. The one for processes counts only for children.
    unshare(
        CloneFlags::CLONE_NEWPID
            | CloneFlags::CLONE_NEWUTS
            | CloneFlags::CLONE_NEWIPC
            | CloneFlags::CLONE_NEWNET,
    )
    .context("no new namespaces")?;
    let folder = Folder::new(&id)?;
    let mut command = Command::new("/proc/self/exe");
    command.arg("inside").arg("--name").arg(&run.name);
    if let Some(cgroup) = &cgroup {
        command.arg("--cgroup").arg(cgroup.path());
    }
    let mut child = command
        .arg(&image)
        .arg(&folder.0)
        .arg("--")
        .args(&run.program)
        .spawn()?;

    // Wait for the end, and pass on all other signals meanwhile. No second thread: the kernel
    // does not allow new ones after CLONE_NEWPID.
    let pid = Pid::from_raw(child.id().cast_signed());
    let status = loop {
        for signal in signals.wait() {
            if signal != SIGCHLD {
                let _ = kill(pid, Signal::try_from(signal).ok());
            }
        }
        if let Some(status) = child.try_wait()? {
            break status;
        }
    };
    let code = status
        .code()
        .or(status.signal().map(|signal| 128 + signal))
        .unwrap_or(1);
    if let Some(cgroup) = &cgroup
        && cgroup.killed_for_memory()
    {
        eprintln!(
            "mug: the kernel has ended it, more than {} memory",
            run.memory.as_deref().unwrap_or("?")
        );
    }
    Ok(ExitCode::from(code as u8))
}

/// An empty folder in which the file system is put together. It is removed when it is dropped.
struct Folder(PathBuf);

impl Folder {
    fn new(id: &str) -> std::io::Result<Self> {
        let path = Path::new("/run/mug").join(id);
        std::fs::create_dir_all(&path)?;
        Ok(Folder(path))
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        // What was mounted in it has disappeared together with the namespace.
        let _ = std::fs::remove_dir(&self.0);
    }
}
```

Four things that you do not notice until they hurt:

1. **No threads after `CLONE_NEWPID`.** The kernel refuses them, because a thread must have the same PID namespace as its process. So we do not wait in a second thread, but with `signals.wait()`, which also wakes up at SIGCHLD.
2. **`Folder` with `Drop`.** Whatever goes wrong with `?` in between: the folder is removed.
3. **`/proc/self/exe`** is our own program, no matter where it is and under which name.
4. **125** as the exit code of the starter itself, so that one can distinguish it from the codes of the program. Docker does the same.

## Step 4: a file system of its own

```scene
title Three layers, one view
image folder 5,0.4 "Image" "only for reading"
up folder 5,2 "changes" "empty, in memory"
over box 45,1.2 "overlay" "puts them together"
root folder 78,1.2 "/" "of the container"
prog person 78,2.8 "Program" "sees only this"
image -- over
up -- over
over -- root
root -- prog
step The image is never changed. A hundred containers can use it at the same time. | image>over "below" blue | image
step Above it lies an empty layer, a file system in memory. | up>over "above" green | up
step Reading: overlay looks into the upper layer first, then into the lower one. | over>root "one view" gray | over
step Writing: the change goes only into the upper layer. If the file comes from the image, it is copied first (copy on write). | prog>root>over>up "write" orange | up
step When the container ends, the upper layer is thrown away. That is why data in a container is gone after a restart. | up>over "gone" red | up
```

```rust title="src/files.rs"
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
```

About the most important lines:

- **`MS_PRIVATE`:** systemd sets all mounts to "shared". So a mount in the new namespace would also appear **outside**. Whoever forgets this line covers the `/proc` of the real computer.
- **`/proc` new:** it shows the processes of the PID namespace in which it is mounted. With the old one, `ps` would go on showing all processes of the host. The glasses would be there, but the photo on the wall would betray everything.
- **Devices:** an ordinary user could create a node for the disk in `/dev`, and read it. So a new, empty `/dev` with only six harmless ones.
- **`pivot_root(".", ".")`:** a known trick. `pivot_root` changes the root of the whole namespace, and places the old one somewhere. Here, over the new one. `umount2` then takes it away. After this, there is **no path at all** back to the files of the host. (`chroot` would be shorter, but root can break out of it.)

## Step 5: become the program

```rust title="src/inside.rs"
//! The second half: furnishes the new world, locks the door, and becomes the program.

use crate::{Inside, files, lockdown};
use anyhow::Context;
use nix::unistd::sethostname;
use std::convert::Infallible;
use std::os::unix::process::CommandExt;
use std::process::Command;

pub fn start(inside: &Inside) -> anyhow::Result<Infallible> {
    // First the budget, so that it counts for everything that comes afterwards. 0 means: me.
    if let Some(cgroup) = &inside.cgroup {
        std::fs::write(cgroup.join("cgroup.procs"), "0").context("not accepted into the cgroup")?;
    }
    sethostname(&inside.name)?;
    files::prepare(&inside.image, &inside.folder)?;
    lockdown::lock().context("the door can't be locked")?;

    let error = Command::new(&inside.program[0])
        .args(&inside.program[1..])
        .env_clear()
        .env(
            "PATH",
            "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        )
        .env("HOME", "/root")
        .env("TERM", std::env::var_os("TERM").unwrap_or("xterm".into()))
        .exec(); // Comes back only if it has failed.
    Err(error).with_context(|| format!("{} can't be started", inside.program[0]))
}
```

`exec` replaces the contents of the process. The process number, the namespaces, the cgroup and the rights remain. So whatever we have taken away before, the program can't get back.

`env_clear`: the variables of the host are none of its business. In them, there are often passwords.

## Step 6: take the keys away

Root in our container has the user number 0. This is the **same** 0 as outside! What he may do is decided by the **capabilities**: root's power, divided into about 40 single keys. We leave 6 of them.

```rust title="src/lockdown.rs"
//! Takes rights away that a program in a container does not need.

use caps::{CapSet, Capability, CapsHashSet};
use seccompiler::{BpfProgram, SeccompAction, SeccompFilter};
use std::collections::BTreeMap;

/// Root inside may keep only these few (the same idea as Docker's list, but shorter).
const KEEP: [Capability; 6] = [
    Capability::CAP_CHOWN,
    Capability::CAP_DAC_OVERRIDE,
    Capability::CAP_FOWNER,
    Capability::CAP_KILL,
    Capability::CAP_SETGID,
    Capability::CAP_SETUID,
];

/// System calls that concern the whole computer, or that have often been used to break out.
const FORBIDDEN: [i64; 18] = [
    libc::SYS_mount,
    libc::SYS_umount2,
    libc::SYS_pivot_root,
    libc::SYS_unshare,
    libc::SYS_setns,
    libc::SYS_reboot,
    libc::SYS_swapon,
    libc::SYS_swapoff,
    libc::SYS_init_module,
    libc::SYS_finit_module,
    libc::SYS_delete_module,
    libc::SYS_kexec_load,
    libc::SYS_bpf,
    libc::SYS_ptrace,
    libc::SYS_perf_event_open,
    libc::SYS_keyctl,
    libc::SYS_add_key,
    libc::SYS_io_uring_setup,
];

pub fn lock() -> anyhow::Result<()> {
    let keep: CapsHashSet = KEEP.into_iter().collect();
    // The bounding set first: afterwards, no program can ever get the others back.
    for capability in caps::runtime::procfs_all_supported(None)? {
        if !keep.contains(&capability) {
            caps::drop(None, CapSet::Bounding, capability)?;
        }
    }
    caps::clear(None, CapSet::Ambient)?;
    for set in [CapSet::Effective, CapSet::Permitted, CapSet::Inheritable] {
        caps::set(None, set, &keep)?;
    }
    // From now on, no program gets more rights through setuid.
    nix::sys::prctl::set_no_new_privs()?;

    let rules: BTreeMap<_, _> = FORBIDDEN.into_iter().map(|call| (call, vec![])).collect();
    let filter: BpfProgram = SeccompFilter::new(
        rules,
        SeccompAction::Allow,
        SeccompAction::Errno(libc::EPERM as u32),
        std::env::consts::ARCH.try_into()?,
    )?
    .try_into()?;
    seccompiler::apply_filter(&filter)?;
    Ok(())
}
```

Three locks, one behind the other:

| Lock | Protects against |
| --- | --- |
| **Capabilities**, also in the *bounding set* | Mount, load modules, change the network, become somebody else |
| **no_new_privs** | A program with setuid that brings new rights along |
| **seccomp** | Dangerous system calls, even if somebody has got the rights nevertheless |

seccomp is a small filter in the kernel. (Yes, in BPF, the grandfather of [eBPF](/programming/rust/48-ebpf/).) Ours is a list of what is **forbidden**. Docker does it the other way round: about 350 are allowed, everything else is not. That is safer, because new system calls are forbidden automatically.

Now it runs for the first time:

```bash
cat > src/cgroup.rs << 'END'
use crate::Run;
use std::path::Path;
/// Comes in the next step.
pub struct Cgroup;
impl Cgroup {
    pub fn new(_id: &str, _run: &Run) -> anyhow::Result<Option<Self>> {
        Ok(None)
    }
    pub fn path(&self) -> &Path {
        Path::new("/")
    }
    pub fn killed_for_memory(&self) -> bool {
        false
    }
}
END
cargo build -q 2> /dev/null
sudo ./target/debug/mug run --name bruna ../image -- sh -c '
hostname
echo "I am number $$, and I am $(id -u)"
ls /
ps
ip -o link | cut -d: -f2'
```

```text
bruna
I am number 1, and I am 0
bin
dev
proc
tmp
PID   USER     COMMAND
    1 0        sh -c  hostname echo "I am number $$, and I am $(id -u)" ls / ps ip -o link | cut -d: -f2
    5 0        {ps} sh -c  hostname echo "I am number $$, and I am $(id -u)" ls / ps ip -o link | cut -d: -f2
 lo
```

One name, two processes (`sh` and `ps`), one network card. And outside, everything is as before. Now let us rattle at the doors:

```bash
sudo ./target/debug/mug run ../image -- sh -c '
echo "changed" > /bin/note && cat /bin/note
mount -t tmpfs none /tmp
echo 1 > /proc/sys/kernel/panic
hostname other
exit 7'
echo "exit code $?"
ls ../image/bin/note
```

```text
changed
mount: permission denied (are you root?)
sh: can't create /proc/sys/kernel/panic: Read-only file system
hostname: sethostname: Operation not permitted
exit code 7
ls: cannot access '../image/bin/note': No such file or directory
```

## Step 7: the purse

A cgroup is a folder. Writing into its files sets the limits. This part needs **cgroup version 2**, which all current distributions have.

```rust title="src/cgroup.rs"
//! The budget: memory, processes, processor time (cgroup version 2).

use crate::Run;
use anyhow::{Context, ensure};
use std::path::{Path, PathBuf};

const TOP: &str = "/sys/fs/cgroup";

/// A cgroup of our own. It is removed when it is dropped.
pub struct Cgroup {
    path: PathBuf,
}

impl Cgroup {
    /// `None` if no limits are wanted.
    pub fn new(id: &str, run: &Run) -> anyhow::Result<Option<Self>> {
        if run.memory.is_none() && run.pids.is_none() && run.cpus.is_none() {
            return Ok(None);
        }
        let top = Path::new(TOP);
        ensure!(
            top.join("cgroup.controllers").exists(),
            "limits need cgroup version 2 at {TOP}"
        );
        std::fs::write(top.join("cgroup.subtree_control"), "+memory +pids +cpu")?;

        let cgroup = Cgroup { path: top.join(id) };
        std::fs::create_dir(&cgroup.path)?;
        if let Some(memory) = &run.memory {
            cgroup.set("memory.max", memory)?;
            cgroup.set("memory.swap.max", "0")?; // Otherwise it would move to the disk instead.
        }
        if let Some(pids) = run.pids {
            cgroup.set("pids.max", &pids.to_string())?;
        }
        if let Some(cpus) = run.cpus {
            // So many microseconds in each section of 100 milliseconds.
            cgroup.set("cpu.max", &format!("{} 100000", (cpus * 100_000.0) as u64))?;
        }
        Ok(Some(cgroup))
    }

    fn set(&self, file: &str, value: &str) -> anyhow::Result<()> {
        std::fs::write(self.path.join(file), value)
            .with_context(|| format!("{file}: {value} was not accepted"))
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    /// Has the kernel had to end somebody because of too much memory?
    pub fn killed_for_memory(&self) -> bool {
        let events = std::fs::read_to_string(self.path.join("memory.events")).unwrap_or_default();
        events.lines().any(|line| {
            line.strip_prefix("oom_kill ")
                .is_some_and(|count| count != "0")
        })
    }
}

impl Drop for Cgroup {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir(&self.path);
    }
}
```

- `subtree_control` switches on which limits the subfolders may have.
- `memory.swap.max` is 0, otherwise the program would not be stopped, but moved to the disk, and everything would become terribly slow.
- The program writes `0` into `cgroup.procs` **itself** (in `inside`), before it does anything else. So everything counts from the beginning.
- `remove_dir` works although there are files in the folder. They are not real ones. And it works only when no process is left in it.

Now three misbehaving programs. `tail` wants to remember all zeros, the second one starts six processes, the third one runs in circles. (This output comes from the virtual machine with Ubuntu 26.04.)

```bash norun
sudo mug run --memory 20M image -- tail /dev/zero; echo "exit code $?"
sudo mug run --pids 5 image -- sh -c 'for i in 1 2 3 4 5 6; do sleep 1 & done; wait'
sudo mug run --cpus 0.5 image -- sh -c 'while :; do :; done' &
sleep 3; head -1 /sys/fs/cgroup/mug-*/cpu.stat
```

```text title="Example run"
mug: the kernel has ended it, more than 20M memory
exit code 137
sh: can't fork: Resource temporarily unavailable
usage_usec 1525609
```

1.5 seconds of computing time in 3 seconds: exactly half a processor. And 137 is an old acquaintance: 128 + 9. Now you know from both sides what it means.

## Step 8: tests

You check a container starter from inside: a script in the container tells what it sees.

```rust title="tests/container.rs"
//! Needs root and `busybox-static`.

use std::os::unix::fs::symlink;
use std::path::PathBuf;
use std::process::Command;
use std::sync::OnceLock;

/// A tiny image: one program that can do the work of 300.
fn image() -> &'static PathBuf {
    static IMAGE: OnceLock<PathBuf> = OnceLock::new();
    IMAGE.get_or_init(|| {
        let image = std::env::temp_dir().join("mug-test-image");
        let _ = std::fs::remove_dir_all(&image);
        std::fs::create_dir_all(image.join("bin")).unwrap();
        std::fs::copy("/bin/busybox", image.join("bin/busybox"))
            .expect("sudo apt install busybox-static");
        for name in [
            "sh", "ls", "ps", "ip", "wc", "cat", "sleep", "hostname", "mount", "grep", "head",
            "tail",
        ] {
            symlink("busybox", image.join("bin").join(name)).unwrap();
        }
        image
    })
}

/// Runs a script in the container. Gives back the exit code, and everything that was printed.
fn mug(options: &[&str], script: &str) -> (i32, String) {
    let output = Command::new(env!("CARGO_BIN_EXE_mug"))
        .arg("run")
        .args(options)
        .arg(image())
        .args(["--", "sh", "-c", script])
        .output()
        .unwrap();
    let text = [output.stdout, output.stderr].concat();
    (
        output.status.code().unwrap(),
        String::from_utf8_lossy(&text).trim().to_string(),
    )
}

#[test]
fn a_world_of_its_own() {
    assert_eq!(
        mug(&["--name", "bruna"], "hostname; echo $$"),
        (0, "bruna\n1".into())
    );
    assert_eq!(
        mug(&[], "ip -o link | wc -l").1,
        "1",
        "only the inner network card"
    );
    let processes = mug(&[], "ls /proc | grep -c '^[0-9]'").1;
    assert!(
        processes.parse::<u32>().unwrap() < 6,
        "{processes} processes are visible"
    );
}

#[test]
fn only_the_image_is_visible() {
    assert_eq!(mug(&[], "ls -A /").1, "bin\ndev\nproc\ntmp");
}

#[test]
fn changes_do_not_reach_the_image() {
    assert_eq!(
        mug(&[], "echo hello > /note; cat /note"),
        (0, "hello".into())
    );
    assert!(!image().join("note").exists());
    assert_eq!(mug(&[], "cat /note").0, 1);
}

#[test]
fn exit_codes_like_docker() {
    assert_eq!(mug(&[], "exit 7").0, 7);
    let code = |program: &str| {
        let mut command = Command::new(env!("CARGO_BIN_EXE_mug"));
        command
            .arg("run")
            .arg(image())
            .arg("--")
            .arg(program)
            .output()
            .unwrap()
            .status
            .code()
    };
    assert_eq!(code("no-such-program"), Some(125));
}

#[test]
fn root_inside_is_not_root_outside() {
    assert_eq!(
        mug(&[], "grep CapEff /proc/self/status").1,
        "CapEff:\t00000000000000eb"
    );
    assert_ne!(mug(&[], "mount -t tmpfs none /tmp").0, 0);
    assert_ne!(mug(&[], "echo 0 > /proc/sys/vm/swappiness").0, 0);
}

#[test]
fn nothing_is_left_behind() {
    mug(&["--name", "guest"], "true");
    let left = std::fs::read_dir("/run/mug").unwrap().flatten();
    let left: Vec<_> = left
        .map(|e| e.file_name())
        .filter(|n| n.to_string_lossy().starts_with("guest-"))
        .collect();
    assert!(left.is_empty(), "{left:?}");
}

#[test]
fn limits() {
    if !std::path::Path::new("/sys/fs/cgroup/cgroup.controllers").exists() {
        eprintln!("skipped: this computer has no cgroup version 2");
        return;
    }
    // `tail` has to remember everything, because there is no line break.
    let (code, text) = mug(&["--memory", "20M"], "tail /dev/zero");
    assert_eq!(code, 137, "{text}");
    assert!(text.contains("more than 20M memory"), "{text}");
    let (_, text) = mug(
        &["--pids", "5"],
        "for i in 1 2 3 4 5 6 7 8; do sleep 1 & done; wait",
    );
    assert!(text.contains("can't fork"), "{text}");
}
```

The tests need root. A small setting lets cargo start them with `sudo`, while the building goes on without it:

```toml title=".cargo/config.toml"
[target.x86_64-unknown-linux-gnu]
runner = "sudo -E"
```

```bash
cargo clippy -q --all-targets
cargo test -q 2>/dev/null | grep 'test result' | tail -1
cd ..
```

```text title="Example run"
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.06s
```

**What you should remember:** A container is a process with glasses (namespaces), a purse (cgroups) and without keys (capabilities, seccomp), standing on a layered file system. The order matters: first your own view, then mount; first furnish, then lock. And whatever is still open from before goes along.

## Troubleshooting

| What you see | Cause |
| --- | --- |
| `no new namespaces: EPERM` | Not root, or you are in a container without the right to do so yourself |
| `the layers can't be put together: EINVAL` | The folder for the changes is itself on an overlay (Docker in Docker), or image and changes lie inside each other |
| `... can't be started: No such file or directory`, but the file exists | It is dynamically linked, and its loader (`/lib64/ld-linux-x86-64.so.2`) is missing in the image |
| Ctrl+C does nothing with `sleep` | Process 1 ignores signals without a handler, see [the init program](/programming/rust/47-linux/#worked-example) |
| `limits need cgroup version 2` | An old system, or cgroup v1 is still mounted |
| `/proc` of the host is empty after an experiment | `MS_PRIVATE` was missing. `sudo umount /proc` (once per attempt) |

## Make it yours

1. **An init.** The program of the container is number 1, with all the duties of it. Let `mug inside` stay as number 1, start the program as a child, pass on signals, and clear away orphans.
2. **Volumes:** `--volume /home/mira/orders:/data` mounts a folder of the host into the container.
3. **Without root:** with a user namespace, somebody who is nobody outside can be root inside.
4. **Network:** a pair of virtual cards (`veth`), one end inside, one outside.
5. **Real images:** read an image in the OCI format (`skopeo copy docker://alpine oci:alpine`), unpack the layers one after the other, and take the command from the configuration.

<details>
<summary>Hints</summary>

1. The code is on the page [Linux from Rust](/programming/rust/47-linux/). `lockdown::lock` belongs before the start of the child. The signals must be set up before.
2. Before `change_root`: create the place, then `mount` with `MS_BIND | MS_REC`. For `:ro`, a second `mount` with `MS_REMOUNT | MS_RDONLY`. Do not follow symbolic links from the image!
3. `CLONE_NEWUSER` first and alone, then write `0 1000 1` into `/proc/PID/uid_map` (from outside), and "deny" into `setgroups`. On Ubuntu, AppArmor prohibits it for unknown programs.
4. `ip link add ... type veth peer name ... netns PID`. In Rust: the crate `rtnetlink`. For the way out, you need forwarding and NAT.
5. `index.json`, then the manifest, then the layers as `tar+gzip`. Files with `.wh.` at the beginning mean "delete". Crates: `oci-spec`, `tar`, `flate2`.

</details>

## Break-fix scenario

Time limit: 30 minutes. `./51-project-container-starter/break.sh`, then `~/rust-labs/51-project-container-starter-broken`. (In a virtual machine, or at least with care: the tests run as root.)

**The message:** "A security check of our container starter. Result: 'From inside the container, one can read the passwords of the host, and root has all the rights.' But we do take them away!"

<details>
<summary>Solution</summary>

1. `cargo test` shows two failures. The first one: `ls -A /` shows a folder `.old` in the container. In it lies the **complete file system of the host**. `pivot_root` has put it there, and nobody has unmounted it. Repair: `umount2("/.old", MNT_DETACH)` and remove the folder, or the trick with `pivot_root(".", ".")`.
2. The second one: `CapEff: 000001fffeffffff` instead of `eb`. In `lockdown.rs`, only the *effective* set is reduced. But with `exec`, the kernel calculates it anew, and for the user 0 it takes everything that the *bounding* set and the *permitted* set allow. So the rights came back in the same moment in which the program began. Repair: drop from the bounding set, and reduce all sets.
3. Lesson: with rights, do not check what your code **does**, but what arrives in the end. `grep Cap /proc/self/status` in the container costs one second.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What is a container from the point of view of the kernel?
- A small virtual machine
+ An ordinary process with its own namespaces, a cgroup and fewer rights
- A special file
! The kernel has no object that is called container.

? Why does mug start itself a second time?
+ A new PID namespace counts only for children
- Because of the speed
- Because clap needs it
! Only the child has the number 1.

? Which mount setting prevents our mounts from appearing outside?
= MS_PRIVATE | private | MS_REC | MS_PRIVATE
! systemd sets shared by default.

? What happens to files that the program in the container changes?
- They are changed in the image
+ They land in the upper layer, and disappear with the container
- Writing is not possible
! Copy on write with overlay.

? Why pivot_root and not chroot?
- pivot_root is quicker
+ Root can break out of a chroot, after pivot_root and umount there is no path back
- chroot does not exist any more
! The old root is really gone afterwards.

? Which exit code does a container have that the kernel has ended because of too much memory?
= 137
! 128 plus 9 for SIGKILL.

? What does seccomp do?
- It encrypts the files
+ It filters system calls
- It counts the memory
! Even whoever has the rights does not get past it.

? In which order?
- Lock, then mount
+ Mount, then lock, then exec
- exec, then mount
! After locking, we could not mount any more ourselves.

? What was the reason for "Leaky Vessels" in runc?
- A weak password
+ A file descriptor of the host that stayed open
- An error in the kernel
! That is why Rust sets O_CLOEXEC for everything that it opens.

? Which capability set limits what a program can ever get with exec?
= bounding | bounding set | Bounding | CapBnd
! That is why we reduce it first.
```

## The same idea in other languages

| Program | Language | Remark |
| --- | --- | --- |
| runc | Go, with a part in C | The standard. The C part runs before the Go runtime starts its threads |
| crun | C | Smaller and quicker |
| youki | Rust | Complete, compatible with Docker and Kubernetes |
| Firecracker | Rust | Goes the other way: tiny virtual machines, start in 125 ms |

See also [Containers](/linux/24-containers/) in the Linux course, where you build the same thing by hand with the shell.

## Oral questions

1. Explain to Mira what a container is, without the word "virtual". (See [What you build](#what-you-build).)
2. What happens from `mug run` until the first line of the program? Name the steps in order. ([Step 3](#step-3-glasses) to [Step 6](#step-6-take-the-keys-away))
3. How do layers work, and what happens when writing? ([Step 4](#step-4-a-file-system-of-its-own))
4. Which three locks are there, and why three? ([Step 6](#step-6-take-the-keys-away))
5. How are the limits for memory and processor set, and what happens when they are exceeded? ([Step 7](#step-7-the-purse))

## Primary sources

- The manual pages `man 7 namespaces`, `man 2 pivot_root`, `man 7 capabilities`, `man 2 seccomp`, `man 7 cgroups`
- [The OCI Runtime Specification](https://github.com/opencontainers/runtime-spec): what a container starter must be able to do
- [youki](https://github.com/youki-dev/youki), a container starter in Rust
- [CVE-2024-21626 at runc](https://github.com/opencontainers/runc/security/advisories/GHSA-xr7r-f8xq-vfvv)
- [Snyk Labs: the hole explained by its finders](https://labs.snyk.io/resources/cve-2024-21626-runc-process-cwd-container-breakout)
- [Liz Rice: Containers From Scratch](https://www.youtube.com/watch?v=8fi7uSYlOdc), a talk with the same idea in Go

```next
win Stage 7 is done. You have measured, opened the grey door, tamed C, cut stamps, talked to the kernel, sat inside it, brought Bruna to life, and built a Docker of your own. "Below" is no longer a dark place.
hook But look at the map on Lena's wall. Forty cafés, one server in each, and all of them ask **one** computer in the office. On New Year's Eve at midnight, everybody orders at the same time. Stage 8 begins with a simple question: what if there were three of them? And who decides which one gets the next guest?
/programming/rust/#stage-8-complex-systems | Stage 8: Complex systems
```
