use std::collections::BTreeMap;
use std::error::Error;

/// Name to version. A `BTreeMap`, because the plan must always have the same order.
fn load(path: &str) -> Result<BTreeMap<String, String>, Box<dyn Error>> {
    let text = std::fs::read_to_string(path).map_err(|e| format!("cannot read {path}: {e}"))?;
    let mut servers = BTreeMap::new();
    for (i, row) in text.lines().enumerate() {
        let (name, version) = row
            .split_once(' ')
            .ok_or_else(|| format!("{path}, line {}: no version", i + 1))?;
        servers.insert(name.to_string(), version.to_string());
    }
    Ok(servers)
}

fn main() -> Result<(), Box<dyn Error>> {
    let want = load("want.txt")?;
    let have = load("have.txt")?;

    let mut create = 0;
    let mut change = 0;
    let mut delete = 0;
    for (name, version) in &want {
        if !have.contains_key(name) {
            println!("create {name} {version}");
            create += 1;
        }
    }
    for (name, new) in &want {
        if let Some(old) = have.get(name)
            && old != new
        {
            println!("change {name} {old} -> {new}");
            change += 1;
        }
    }
    for (name, version) in &have {
        if !want.contains_key(name) {
            println!("delete {name} {version}");
            delete += 1;
        }
    }
    let unchanged = want.len() - create - change;
    println!("{create} create, {change} change, {delete} delete, {unchanged} unchanged");
    Ok(())
}
