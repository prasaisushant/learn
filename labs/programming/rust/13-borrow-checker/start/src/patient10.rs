struct Table {
    number: u32,
    guests: Vec<String>,
}

fn free_table(tables: &mut Vec<Table>) -> Option<&mut Table> {
    for table in tables.iter_mut() {
        if table.guests.is_empty() {
            return Some(table);
        }
    }
    tables.push(Table {
        number: 99,
        guests: Vec::new(),
    });
    tables.last_mut()
}

pub fn run() -> String {
    let mut tables = vec![Table {
        number: 1,
        guests: vec!["Ada".to_string()],
    }];
    if let Some(table) = free_table(&mut tables) {
        table.guests.push("Ben".to_string());
    }
    let last = &tables[1];
    format!("table {}: {:?}", last.number, last.guests)
}
