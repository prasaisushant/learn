use std::cell::{Cell, RefCell};
use std::rc::{Rc, Weak};

struct Table {
    number: u32,
    orders: RefCell<Vec<Rc<Order>>>,
}

struct Order {
    drink: String,
    done: Cell<bool>,
    /// The way back holds nothing tight.
    table: Weak<Table>,
}

impl Drop for Table {
    fn drop(&mut self) {
        println!("table {} is free", self.number);
    }
}

fn order(table: &Rc<Table>, drink: &str) {
    let order = Rc::new(Order {
        drink: drink.to_string(),
        done: Cell::new(false),
        table: Rc::downgrade(table),
    });
    table.orders.borrow_mut().push(order);
}

/// Makes all drinks. Whoever orders cake also gets a glass of water.
fn cook(table: &Rc<Table>) {
    let mut water = 0;
    for o in table.orders.borrow().iter() {
        if let Some(table) = o.table.upgrade() {
            println!("{} for table {}", o.drink, table.number);
        }
        o.done.set(true);
        if o.drink == "Cake" {
            water += 1;
        }
    }
    // Here, the loan is over, and the list may be changed.
    for _ in 0..water {
        order(table, "Water");
    }
}

fn main() {
    for (number, drinks) in [(1, vec!["Latte", "Tea"]), (2, vec!["Cake", "Mocha"])] {
        let table = Rc::new(Table {
            number,
            orders: RefCell::default(),
        });
        for drink in drinks {
            order(&table, drink);
        }
        cook(&table);
        let open = table
            .orders
            .borrow()
            .iter()
            .filter(|o| !o.done.get())
            .count();
        println!("{open} still open");
    }
}
