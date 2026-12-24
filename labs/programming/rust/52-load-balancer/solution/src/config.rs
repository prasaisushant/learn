use anyhow::{Context, ensure};
use serde::Deserialize;
use std::net::SocketAddr;
use std::path::Path;

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub listen: SocketAddr,
    pub backends: Vec<SocketAddr>,
    /// More requests than this at the same time are refused.
    #[serde(default = "thousand")]
    pub max_in_flight: usize,
    /// How long a backend may take until its answer begins.
    #[serde(default = "thousand_ms")]
    pub answer_ms: u64,
    /// Pause between two health checks.
    #[serde(default = "thousand_ms")]
    pub check_ms: u64,
}

fn thousand() -> usize {
    1000
}

fn thousand_ms() -> u64 {
    1000
}

impl Config {
    pub fn read(path: &Path) -> anyhow::Result<Self> {
        let text = std::fs::read_to_string(path)
            .with_context(|| format!("{} can't be read", path.display()))?;
        let config: Config =
            toml::from_str(&text).with_context(|| format!("{} is wrong", path.display()))?;
        config.check()?;
        Ok(config)
    }

    pub fn check(&self) -> anyhow::Result<()> {
        ensure!(
            !self.backends.is_empty(),
            "no backends: this would refuse everybody"
        );
        ensure!(
            self.max_in_flight > 0,
            "max_in_flight is 0: this would refuse everybody"
        );
        ensure!(
            self.answer_ms > 0 && self.check_ms > 0,
            "a time of 0 makes no sense"
        );
        Ok(())
    }
}
