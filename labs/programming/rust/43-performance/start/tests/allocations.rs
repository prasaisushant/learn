//! Counts the allocations. This file has only one test, so nobody else disturbs the count.

use performance::{make_log, quick};
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};

struct Counting;
static COUNT: AtomicU64 = AtomicU64::new(0);

// SAFETY: everything is passed on unchanged to the allocator of the system.
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        COUNT.fetch_add(1, Relaxed);
        unsafe { System.alloc(layout) }
    }
    unsafe fn dealloc(&self, pointer: *mut u8, layout: Layout) {
        unsafe { System.dealloc(pointer, layout) }
    }
}

#[global_allocator]
static ALLOCATOR: Counting = Counting;

#[test]
fn at_most_100_allocations() {
    let text = make_log(100_000, 1_000, 3);
    let before = COUNT.load(Relaxed);
    let top = quick::top_customers(&text, 10);
    let count = COUNT.load(Relaxed) - before;
    assert_eq!(top.len(), 10);
    assert!(count <= 100, "{count} allocations, 100 are allowed");
}
