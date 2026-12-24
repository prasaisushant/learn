// Story: the loop gives a table to the caller, so its loan lasts longer than the function, and then something is pushed.
// Owner: `tables`.
// Repair: first find the position, a number holds no loan.
struct Table {
    number: u32,
    guests: Vec<String>,
}

fn free_table(tables: &mut Vec<Table>) -> Option<&mut Table> {
    let free = tables.iter().position(|table| table.guests.is_empty());
    let place = match free {
        Some(place) => place,
        None => {
            tables.push(Table {
                number: 99,
                guests: Vec::new(),
            });
            tables.len() - 1
        }
    };
    tables.get_mut(place)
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
