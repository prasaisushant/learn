/// Groups equal neighbours: a a b a becomes (a, 2) (b, 1) (a, 1).
pub struct Runs<I: Iterator> {
    inner: I, // and whatever else you need
}

impl<I: Iterator<Item: PartialEq>> Iterator for Runs<I> {
    type Item = (I::Item, usize);

    fn next(&mut self) -> Option<Self::Item> {
        todo!()
    }
}

/// Gives every iterator the method `runs`.
pub trait RunsExt: Iterator + Sized {
    fn runs(self) -> Runs<Self>;
}

impl<I: Iterator<Item: PartialEq>> RunsExt for I {
    fn runs(self) -> Runs<Self> {
        Runs { inner: self }
    }
}
