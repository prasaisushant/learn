use crate::queue::{self, Job};
use anyhow::{Context, bail};
use sqlx::postgres::PgListener;
use sqlx::{PgPool, PgTransaction};
use std::sync::Arc;
use std::time::Duration;
use tokio::task::JoinSet;
use tokio::time::{MissedTickBehavior, interval, sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::AbortOnDropHandle;

/// The work itself. Everything that is written with `work` counts only if the job is finished.
pub trait Work: Send + Sync + 'static {
    fn run(&self, job: &Job, work: &mut PgTransaction<'_>)
    -> impl Future<Output = anyhow::Result<()>> + Send;
}

#[derive(Clone, Copy)]
pub struct Settings {
    /// So many jobs at the same time.
    pub hands: usize,
    pub lease: Duration,
    /// Look into the table at least this often, also if nobody has called.
    pub look: Duration,
    /// When stopping: how long the running jobs may still take.
    pub end: Duration,
}

/// Runs until `stop`, and then finishes what it has begun.
pub async fn run(
    db: PgPool,
    work: impl Work,
    settings: Settings,
    stop: CancellationToken,
) -> anyhow::Result<()> {
    let work = Arc::new(work);
    let mut bell = PgListener::connect_with(&db).await?;
    bell.listen("jobs").await?;
    let mut look = interval(settings.look);
    look.set_missed_tick_behavior(MissedTickBehavior::Delay);
    let mut running = JoinSet::new();

    while !stop.is_cancelled() {
        let free = settings.hands - running.len();
        if free > 0 {
            // A short failure of the database is no reason to die.
            match queue::take(&db, free as i64, settings.lease).await {
                Ok(jobs) => {
                    for job in jobs {
                        running.spawn(one(db.clone(), work.clone(), job, settings.lease));
                    }
                }
                Err(error) => tracing::error!(%error, "can't fetch any jobs"),
            }
        }
        tokio::select! {
            _ = running.join_next(), if !running.is_empty() => {}
            _ = bell.recv(), if running.len() < settings.hands => {}
            _ = look.tick() => {
                let care = async { anyhow::Ok((queue::rescue(&db).await?, queue::tick(&db).await?)) };
                match care.await {
                    Ok((0, _)) => {}
                    Ok((lost, _)) => tracing::warn!(lost, "taken over from dead workers"),
                    Err(error) => tracing::error!(%error, "can't look after the table"),
                }
            }
            _ = stop.cancelled() => {}
        }
    }
    let rest = async { while running.join_next().await.is_some() {} };
    if timeout(settings.end, rest).await.is_err() {
        // Their leases run out, and somebody else takes over.
        tracing::warn!("some jobs were not finished in time");
    }
    Ok(())
}

/// One job, from the start to the entry in the table.
async fn one<W: Work>(db: PgPool, work: Arc<W>, job: Job, lease: Duration) {
    let (inner_db, inner_job) = (db.clone(), job.clone());
    // A task of its own, so that a panic does not take the worker with it. But it ends when we end.
    let mut task = AbortOnDropHandle::new(tokio::spawn(async move {
        let mut transaction = inner_db.begin().await?;
        work.run(&inner_job, &mut transaction).await?;
        transaction.commit().await.context("commit")?;
        let mut transaction = inner_db.begin().await?;
        if !queue::done(&mut transaction, &inner_job).await? {
            bail!("the job belongs to somebody else by now");
        }
        transaction.commit().await.context("commit")
    }));
    let lost = async {
        loop {
            sleep(lease / 3).await;
            match timeout(lease / 3, queue::extend(&db, &job, lease)).await {
                Ok(Ok(true)) => {}
                Ok(Ok(false)) => return,
                problem => tracing::warn!(id = job.id, ?problem, "can't extend"),
            }
        }
    };
    let result = tokio::select! {
        result = &mut task => result,
        () = lost => {
            tracing::warn!(id = job.id, "somebody else has it, stopping");
            return; // and with it goes the task
        }
    };
    let error = match result {
        Ok(Ok(())) => return,
        Ok(Err(error)) => format!("{error:#}"),
        Err(panic) => format!("{panic}"),
    };
    tracing::warn!(id = job.id, attempt = job.attempt, error, "failed");
    if let Err(error) = queue::failed(&db, &job, &error).await {
        // No matter: the lease runs out.
        tracing::error!(id = job.id, %error, "can't note the failure");
    }
}
