use std::cell::{Cell, RefCell};
use std::rc::Rc;

struct Table {
    number: u32,
    orders: RefCell<Vec<Rc<Order>>>,
}

struct Order {
    drink: String,
    done: Cell<bool>,
    table: Rc<Table>,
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
        table: Rc::clone(table),
    });
    table.orders.borrow_mut().push(order);
}

/// Makes all drinks. Whoever orders cake also gets a glass of water.
fn cook(table: &Rc<Table>) {
    for o in table.orders.borrow().iter() {
        println!("{} for table {}", o.drink, o.table.number);
        o.done.set(true);
        if o.drink == "Cake" {
            order(table, "Water");
        }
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
