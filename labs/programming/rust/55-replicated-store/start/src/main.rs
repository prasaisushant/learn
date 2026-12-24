use anyhow::Context;
use std::collections::BTreeMap;
use std::path::PathBuf;
use trio::{raft::Id, server};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let [id, addresses, journal] = arguments.as_slice() else {
        anyhow::bail!("usage: trio NUMBER ADDRESS,ADDRESS,ADDRESS JOURNAL");
    };
    let id: Id = id.parse().context("the number")?;
    let addresses: BTreeMap<Id, String> =
        (1..).zip(addresses.split(',').map(String::from)).collect();
    let own = addresses.get(&id).context("there is no address with this number")?;
    let listener = tokio::net::TcpListener::bind(own).await?;
    let app = server::start(id, addresses, PathBuf::from(journal))?;
    axum::serve(listener, app).await?;
    Ok(())
}
