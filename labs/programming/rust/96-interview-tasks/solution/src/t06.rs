use std::iter::Peekable;

/// Groups equal neighbours: a a b a becomes (a, 2) (b, 1) (a, 1).
pub struct Runs<I: Iterator> {
    inner: Peekable<I>,
}

impl<I: Iterator<Item: PartialEq>> Iterator for Runs<I> {
    type Item = (I::Item, usize);

    fn next(&mut self) -> Option<Self::Item> {
        let first = self.inner.next()?;
        let mut count = 1;
        while self.inner.next_if(|next| *next == first).is_some() {
            count += 1;
        }
        Some((first, count))
    }
}

/// Gives every iterator the method `runs`.
pub trait RunsExt: Iterator + Sized {
    fn runs(self) -> Runs<Self>;
}

impl<I: Iterator<Item: PartialEq>> RunsExt for I {
    fn runs(self) -> Runs<Self> {
        Runs { inner: self.peekable() }
    }
}
