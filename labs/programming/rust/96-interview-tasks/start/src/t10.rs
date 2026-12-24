/// Remembers answers. If many ask for the same at once, only one question goes out.
#[derive(Default)]
pub struct Answers {
    // your fields
}

impl Answers {
    /// An error is not remembered: the next one may try again.
    pub async fn get<F, Fut>(&self, key: &str, ask: F) -> Result<String, String>
    where
        F: FnOnce() -> Fut,
        Fut: Future<Output = Result<String, String>>,
    {
        todo!()
    }
}
