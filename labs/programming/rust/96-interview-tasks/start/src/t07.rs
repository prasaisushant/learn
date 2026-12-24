/// Calculates `work` for each element with `threads` threads. The results keep the order.
pub fn parallel_map<T, R, F>(items: &[T], threads: usize, work: F) -> Vec<R>
where
    T: Sync,
    R: Send,
    F: Fn(&T) -> R + Sync,
{
    todo!()
}
