//! Reports every program that is started on this computer.

use aya::maps::{PerCpuHashMap, RingBuf};
use aya::programs::RawTracePoint;
use aya::{Ebpf, include_bytes_aligned};
use std::collections::BTreeMap;

pub use starts_common::Start;

pub struct Watcher {
    ebpf: Ebpf,
}

impl Watcher {
    /// Loads the kernel part. From now on, every start is reported.
    pub fn new() -> anyhow::Result<Self> {
        let mut ebpf = Ebpf::load(include_bytes_aligned!(concat!(env!("OUT_DIR"), "/starts")))?;
        let program: &mut RawTracePoint = ebpf
            .program_mut("started")
            .expect("the program `started`")
            .try_into()?;
        program.load()?;
        program.attach("sched_process_exec")?;
        Ok(Watcher { ebpf })
    }

    /// Everything that has been reported since the last call.
    pub fn new_starts(&mut self) -> anyhow::Result<Vec<Start>> {
        let mut ring = RingBuf::try_from(self.ebpf.map_mut("STARTS").expect("the map `STARTS`"))?;
        let mut starts = Vec::new();
        while let Some(bytes) = ring.next() {
            assert!(bytes.len() >= size_of::<Start>());
            // SAFETY: the kernel part writes exactly this type, and every combination of bytes is valid.
            starts.push(unsafe { bytes.as_ptr().cast::<Start>().read_unaligned() });
        }
        Ok(starts)
    }

    /// How often was each name started? All cores together.
    pub fn counts(&self) -> anyhow::Result<BTreeMap<String, u64>> {
        let map = self.ebpf.map("COUNTS").expect("the map `COUNTS`");
        let counts: PerCpuHashMap<_, [u8; 16], u64> = PerCpuHashMap::try_from(map)?;
        let mut result = BTreeMap::new();
        for entry in counts.iter() {
            let (name, per_core) = entry?;
            result.insert(text(&name), per_core.iter().sum());
        }
        Ok(result)
    }
}

/// Everything up to the first zero.
pub fn text(bytes: &[u8]) -> String {
    let end = bytes.iter().position(|&b| b == 0).unwrap_or(bytes.len());
    String::from_utf8_lossy(&bytes[..end]).into_owned()
}
