use std::cell::{Cell, RefCell};
use std::rc::{Rc, Weak};

struct Dir {
    name: String,
    /// `Cell`, so that `grow` works with `&self`.
    size: Cell<u64>,
    /// Holds tight: a directory owns what is in it.
    children: RefCell<Vec<Rc<Dir>>>,
    /// Only a telephone number. Otherwise parent and child would hold each other for ever.
    parent: Option<Weak<Dir>>,
}

impl Dir {
    fn root(name: &str, size: u64) -> Rc<Self> {
        Self::new(name, size, None)
    }

    fn new(name: &str, size: u64, parent: Option<Weak<Dir>>) -> Rc<Self> {
        Rc::new(Self {
            name: name.to_string(),
            size: Cell::new(size),
            children: RefCell::default(),
            parent,
        })
    }

    fn add(self: &Rc<Self>, name: &str, size: u64) -> Rc<Dir> {
        let child = Self::new(name, size, Some(Rc::downgrade(self)));
        self.children.borrow_mut().push(Rc::clone(&child));
        child
    }

    fn total(&self) -> u64 {
        let below: u64 = self.children.borrow().iter().map(|c| c.total()).sum();
        self.size.get() + below
    }

    fn path(&self) -> String {
        let Some(parent) = &self.parent else {
            return self.name.clone();
        };
        match parent.upgrade() {
            Some(parent) if parent.parent.is_none() => format!("/{}", self.name),
            Some(parent) => format!("{}/{}", parent.path(), self.name),
            None => format!("?/{}", self.name),
        }
    }

    fn grow(&self, by: u64) {
        self.size.set(self.size.get() + by);
    }
}

impl Drop for Dir {
    fn drop(&mut self) {
        println!("gone: {}", self.name);
    }
}

fn main() {
    let root = Dir::root("/", 1);
    let var = root.add("var", 10);
    let log = var.add("log", 100);
    let nginx = log.add("nginx", 1000);
    root.add("etc", 5);
    println!("{} {}", root.total(), var.total());
    println!("{} {} {}", root.path(), var.path(), nginx.path());
    nginx.grow(500);
    println!("{} {}", root.total(), log.total());

    drop(var);
    println!("var is still in the tree: {}", root.total());
    drop(root);
    println!("{} {}", log.path(), log.total());
}
