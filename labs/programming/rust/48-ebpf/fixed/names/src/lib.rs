//! Counts the files that a process opens, and how long their names are.

use aya::maps::PerCpuArray;
use aya::programs::RawTracePoint;
use aya::{Ebpf, EbpfLoader, include_bytes_aligned};

pub struct Names {
    ebpf: Ebpf,
}

impl Names {
    /// Watches the process with the number `pid`.
    pub fn watch(pid: u32) -> anyhow::Result<Self> {
        let mut ebpf = EbpfLoader::new()
            .override_global("WATCHED", &pid, true)
            .load(include_bytes_aligned!(concat!(env!("OUT_DIR"), "/names")))?;
        let program: &mut RawTracePoint = ebpf
            .program_mut("opened")
            .expect("the program `opened`")
            .try_into()?;
        program.load()?;
        program.attach("sys_enter")?;
        Ok(Names { ebpf })
    }

    /// How many files were opened, all cores together.
    pub fn opened(&self) -> anyhow::Result<u64> {
        let map: PerCpuArray<_, u64> =
            PerCpuArray::try_from(self.ebpf.map("OPENED").expect("the map `OPENED`"))?;
        Ok(map.get(&0, 0)?.iter().sum())
    }

    /// How many names had this length?
    pub fn with_length(&self, length: usize) -> anyhow::Result<u64> {
        let map = self.ebpf.map("LENGTHS").expect("the map `LENGTHS`");
        let map: PerCpuArray<_, [u64; 64]> = PerCpuArray::try_from(map)?;
        Ok(map
            .get(&0, 0)?
            .iter()
            .map(|lengths| lengths[length.min(63)])
            .sum())
    }
}
