use std::collections::HashMap;
use std::sync::{Arc, Mutex};
use tokio::sync::OnceCell;

/// Remembers answers. If many ask for the same at once, only one question goes out.
#[derive(Default)]
pub struct Answers {
    cells: Mutex<HashMap<String, Arc<OnceCell<String>>>>,
}

impl Answers {
    /// An error is not remembered: the next one may try again.
    pub async fn get<F, Fut>(&self, key: &str, ask: F) -> Result<String, String>
    where
        F: FnOnce() -> Fut,
        Fut: Future<Output = Result<String, String>>,
    {
        let cell = {
            let mut cells = self.cells.lock().unwrap();
            cells.entry(key.to_string()).or_default().clone()
        };
        cell.get_or_try_init(ask).await.cloned()
    }
}
