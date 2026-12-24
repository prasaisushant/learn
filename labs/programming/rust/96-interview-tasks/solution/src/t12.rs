use tokio::sync::{mpsc, oneshot};
use tokio::task::JoinHandle;

pub struct Job {
    pub number: u32,
    pub done: oneshot::Sender<u32>,
}

/// A kitchen with one cook. The queue has 10 places.
pub struct Kitchen {
    jobs: mpsc::Sender<Job>,
    cook: JoinHandle<u32>,
}

impl Kitchen {
    pub fn open() -> Self {
        let (jobs, mut queue) = mpsc::channel::<Job>(10);
        let cook = tokio::spawn(async move {
            let mut cooked = 0;
            while let Some(job) = queue.recv().await {
                // The guest may have gone. The others are still waiting.
                let _ = job.done.send(job.number * 2);
                cooked += 1;
            }
            cooked
        });
        Kitchen { jobs, cook }
    }

    /// `None` if the kitchen is closed.
    pub async fn order(&self, number: u32) -> Option<u32> {
        let (done, answer) = oneshot::channel();
        self.jobs.send(Job { number, done }).await.ok()?;
        answer.await.ok()
    }

    /// Only hands it in, and doesn't wait for it.
    pub async fn hand_in(&self, number: u32) {
        let (done, _) = oneshot::channel();
        let _ = self.jobs.send(Job { number, done }).await;
    }

    /// Accepts nothing more, finishes everything in the queue, and says how many there were in total.
    pub async fn close(self) -> u32 {
        drop(self.jobs);
        self.cook.await.expect("the cook has panicked")
    }
}
