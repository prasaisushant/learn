//! The table and the rules. Every function is one statement or one transaction.
use serde_json::Value;
use sqlx::{PgExecutor, PgPool, PgTransaction, Result};
use std::time::Duration;

/// After so many attempts, a job is dead. Then a person has to look at it.
pub const ATTEMPTS: i32 = 5;

#[derive(Clone, Debug, PartialEq, sqlx::FromRow)]
pub struct Job {
    pub id: i64,
    pub kind: String,
    pub payload: Value,
    /// Counts up with every start. It is also the proof that this start is still the valid one.
    pub attempt: i32,
}

/// Works on a pool, or in your own transaction. `None`: there is already a job with this key.
pub async fn add(
    db: impl PgExecutor<'_>,
    kind: &str,
    payload: Value,
    key: Option<&str>,
) -> Result<Option<i64>> {
    sqlx::query_scalar(
        "INSERT INTO jobs (kind, payload, key) VALUES ($1, $2, $3)
         ON CONFLICT (key) DO NOTHING RETURNING id",
    )
    .bind(kind)
    .bind(payload)
    .bind(key)
    .fetch_optional(db)
    .await
}

/// Lends out jobs that are due. Several workers never get the same one.
pub async fn take(db: &PgPool, most: i64, lease: Duration) -> Result<Vec<Job>> {
    sqlx::query_as(
        "UPDATE jobs SET state = 'running', attempt = attempt + 1, lease_until = now() + $2
         WHERE id IN (
             SELECT id FROM jobs WHERE state = 'waiting' AND run_at <= now()
             ORDER BY run_at, id LIMIT $1
             FOR UPDATE SKIP LOCKED)
         RETURNING id, kind, payload, attempt",
    )
    .bind(most)
    .bind(lease)
    .fetch_all(db)
    .await
}

/// "I'm still working on it." `false`: the job is no longer yours. Stop at once.
pub async fn extend(db: &PgPool, job: &Job, lease: Duration) -> Result<bool> {
    let query = sqlx::query(
        "UPDATE jobs SET lease_until = now() + $3
         WHERE id = $1 AND attempt = $2 AND state = 'running'",
    );
    Ok(query.bind(job.id).bind(job.attempt).bind(lease).execute(db).await?.rows_affected() == 1)
}

/// Belongs into the same transaction as the work itself. `false`: the job is no longer yours.
pub async fn done(work: &mut PgTransaction<'_>, job: &Job) -> Result<bool> {
    let query = sqlx::query(
        "UPDATE jobs SET state = 'done', lease_until = NULL, error = NULL
         WHERE id = $1 AND attempt = $2 AND state = 'running'",
    );
    Ok(query.bind(job.id).bind(job.attempt).execute(&mut **work).await?.rows_affected() == 1)
}

/// Puts the job back, with a pause that grows. Or it is dead.
pub async fn failed(db: &PgPool, job: &Job, error: &str) -> Result<()> {
    let pause = pause(job.attempt, rand::random());
    let query = sqlx::query(
        "UPDATE jobs SET state = CASE WHEN attempt >= $3 THEN 'dead' ELSE 'waiting' END,
             run_at = now() + $4, lease_until = NULL, error = $5
         WHERE id = $1 AND attempt = $2 AND state = 'running'",
    );
    query.bind(job.id).bind(job.attempt).bind(ATTEMPTS).bind(pause).bind(error).execute(db).await.map(drop)
}

/// 1 s, 2 s, 4 s ... at most an hour, and of that between half and all, so that not all come back together.
pub fn pause(attempt: i32, chance: f64) -> Duration {
    let full = 2f64.powi(attempt - 1).min(3600.0);
    Duration::from_millis((full * (0.5 + chance / 2.0) * 1000.0) as u64)
}

/// Jobs whose worker has not been heard from any more. Gives their number.
pub async fn rescue(db: &PgPool) -> Result<u64> {
    let query = sqlx::query(
        "UPDATE jobs SET state = CASE WHEN attempt >= $1 THEN 'dead' ELSE 'waiting' END,
             run_at = now(), lease_until = NULL, error = 'the worker has disappeared'
         WHERE state = 'running' AND lease_until < now()",
    );
    Ok(query.bind(ATTEMPTS).execute(db).await?.rows_affected())
}

/// Makes jobs out of the schedules that are due. May run in all workers at the same time.
pub async fn tick(db: &PgPool) -> Result<usize> {
    let mut all = db.begin().await?;
    let due: Vec<(String, String, Value, String)> = sqlx::query_as(
        "SELECT name, kind, payload, name || ' ' || next_at::text FROM schedules
         WHERE next_at <= now() FOR UPDATE SKIP LOCKED",
    )
    .fetch_all(&mut *all)
    .await?;
    for (name, kind, payload, key) in &due {
        add(&mut *all, kind, payload.clone(), Some(key)).await?;
        // After a long break, one job is enough. It does not have to catch up on all of them.
        sqlx::query(
            "UPDATE schedules SET next_at = next_at + every * ceil(
                 extract(epoch FROM now() - next_at) / extract(epoch FROM every) + 0.000001)
             WHERE name = $1",
        )
        .bind(name)
        .execute(&mut *all)
        .await?;
    }
    all.commit().await?;
    Ok(due.len())
}
