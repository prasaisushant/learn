use nightshift::queue::{Job, add, done, extend, failed, pause, rescue, take, tick};
use nightshift::worker::{Settings, Work, run};
use rand::RngExt;
use serde_json::{Value, json};
use sqlx::{PgPool, PgTransaction, query, query_as, query_scalar};
use std::collections::BTreeSet;
use std::time::{Duration, Instant};
use tokio::task::JoinSet;
use tokio::time::{sleep, timeout};
use tokio_util::sync::CancellationToken;

const LONG: Duration = Duration::from_secs(60);
const SHORT: Duration = Duration::from_millis(50);

async fn states(db: &PgPool) -> Vec<(String, i64)> {
    query_as("SELECT state, count(*) FROM jobs GROUP BY state ORDER BY state").fetch_all(db).await.unwrap()
}

#[sqlx::test]
async fn the_same_key_twice_is_one_job(db: PgPool) {
    assert!(add(&db, "tea", json!({}), Some("a")).await.unwrap().is_some());
    assert!(add(&db, "tea", json!({}), Some("a")).await.unwrap().is_none());
    assert!(add(&db, "tea", json!({}), None).await.unwrap().is_some());
}

#[sqlx::test]
async fn a_job_exists_only_if_the_order_exists(db: PgPool) {
    let mut order = db.begin().await.unwrap();
    add(&mut *order, "receipt", json!({}), None).await.unwrap();
    order.rollback().await.unwrap();
    assert_eq!(states(&db).await, []);
}

#[sqlx::test]
async fn nobody_gets_the_same_job(db: PgPool) {
    for _ in 0..100 {
        add(&db, "tea", json!({}), None).await.unwrap();
    }
    let mut workers = JoinSet::new();
    for _ in 0..10 {
        let db = db.clone();
        workers.spawn(async move { take(&db, 15, LONG).await.unwrap() });
    }
    let jobs: Vec<Job> = workers.join_all().await.into_iter().flatten().collect();
    assert_eq!(jobs.len(), 100);
    assert_eq!(jobs.iter().map(|job| job.id).collect::<BTreeSet<_>>().len(), 100);
}

#[sqlx::test]
async fn whoever_was_thought_dead_may_not_finish(db: PgPool) {
    add(&db, "tea", json!({}), None).await.unwrap();
    let old = take(&db, 1, SHORT).await.unwrap().remove(0);
    assert!(extend(&db, &old, SHORT).await.unwrap());
    sleep(SHORT * 2).await;
    assert_eq!(rescue(&db).await.unwrap(), 1);
    let new = take(&db, 1, LONG).await.unwrap().remove(0);
    assert_eq!((new.id, new.attempt), (old.id, 2));

    // The old one was only asleep, and comes back.
    let mut work = db.begin().await.unwrap();
    assert!(!done(&mut work, &old).await.unwrap());
    work.rollback().await.unwrap();
    assert!(!extend(&db, &old, LONG).await.unwrap());
    failed(&db, &old, "too late").await.unwrap();
    assert_eq!(states(&db).await, [("running".into(), 1)]);
    let mut work = db.begin().await.unwrap();
    assert!(done(&mut work, &new).await.unwrap());
}

#[sqlx::test]
async fn after_five_attempts_it_is_over(db: PgPool) {
    add(&db, "tea", json!({}), None).await.unwrap();
    for attempt in 1..=5 {
        let job = take(&db, 1, LONG).await.unwrap().remove(0);
        assert_eq!(job.attempt, attempt);
        failed(&db, &job, "no water").await.unwrap();
        assert_eq!(take(&db, 1, LONG).await.unwrap(), [], "there must be a pause first");
        query("UPDATE jobs SET run_at = now()").execute(&db).await.unwrap();
    }
    assert_eq!(states(&db).await, [("dead".into(), 1)]);
    assert!(pause(1, 0.0) >= Duration::from_millis(500) && pause(30, 1.0) <= Duration::from_secs(3600));
}

#[sqlx::test]
async fn a_schedule_gives_one_job_per_time(db: PgPool) {
    let sql = "INSERT INTO schedules VALUES ('night', 'close', '{}', '1 day', now() - interval '10 days')";
    query(sql).execute(&db).await.unwrap();
    let mut workers = JoinSet::new();
    for _ in 0..8 {
        let db = db.clone();
        workers.spawn(async move { tick(&db).await.unwrap() });
    }
    assert_eq!(workers.join_all().await.into_iter().sum::<usize>(), 1);
    assert_eq!(states(&db).await, [("waiting".into(), 1)]);
    let future: bool =
        query_scalar("SELECT next_at > now() AND next_at <= now() + interval '1 day' FROM schedules")
            .fetch_one(&db)
            .await
            .unwrap();
    assert!(future);
}

/// Work that goes wrong in every way that exists.
struct Unlucky;

impl Work for Unlucky {
    async fn run(&self, job: &Job, work: &mut PgTransaction<'_>) -> anyhow::Result<()> {
        let sql = "INSERT INTO statements (cafe, month) VALUES ($1, 'January')";
        query(sql).bind(job.id as i32).execute(&mut **work).await?;
        sleep(Duration::from_millis(5)).await;
        match rand::rng().random_range(0..10) {
            0 if job.attempt < 4 => anyhow::bail!("no water"),
            1 if job.attempt < 4 => panic!("the machine is on fire"),
            _ => Ok(()),
        }
    }
}

const SETTINGS: Settings =
    Settings { hands: 4, lease: Duration::from_millis(300), look: Duration::from_millis(50), end: LONG };

#[sqlx::test]
async fn each_job_has_its_effect_exactly_once(db: PgPool) {
    for _ in 0..100 {
        add(&db, "statement", Value::Null, None).await.unwrap();
    }
    let start = Instant::now();
    while states(&db).await != [("done".into(), 100)] {
        assert!(start.elapsed() < Duration::from_secs(20), "{:?}", states(&db).await);
        let worker = tokio::spawn(run(db.clone(), Unlucky, SETTINGS, CancellationToken::new()));
        let some = rand::rng().random_range(20..60);
        sleep(Duration::from_millis(some)).await;
        worker.abort(); // power cut
        let _ = worker.await;
        query("UPDATE jobs SET run_at = now() WHERE state = 'waiting'").execute(&db).await.unwrap();
    }
    let sql = "SELECT count(*), count(DISTINCT cafe) FROM statements";
    assert_eq!(query_as::<_, (i64, i64)>(sql).fetch_one(&db).await.unwrap(), (100, 100));
}

struct Slow;

impl Work for Slow {
    async fn run(&self, _: &Job, _: &mut PgTransaction<'_>) -> anyhow::Result<()> {
        sleep(Duration::from_millis(900)).await;
        Ok(())
    }
}

/// Three times as long as the lease. The worker has to report in between.
#[sqlx::test]
async fn long_work_keeps_its_lease_and_stopping_waits(db: PgPool) {
    add(&db, "film", json!({}), None).await.unwrap();
    let stop = CancellationToken::new();
    let worker = tokio::spawn(run(db.clone(), Slow, SETTINGS, stop.clone()));
    sleep(Duration::from_millis(600)).await;
    assert_eq!(rescue(&db).await.unwrap(), 0);
    stop.cancel();
    timeout(Duration::from_secs(5), worker).await.expect("does not stop").unwrap().unwrap();
    let attempt: i32 =
        query_scalar("SELECT attempt FROM jobs WHERE state = 'done'").fetch_one(&db).await.unwrap();
    assert_eq!(attempt, 1);
}

/// The bell rings, nobody waits for the next look into the table.
#[sqlx::test]
async fn a_new_job_starts_at_once(db: PgPool) {
    let settings = Settings { look: LONG, ..SETTINGS };
    let stop = CancellationToken::new();
    let worker = tokio::spawn(run(db.clone(), Unlucky, settings, stop.clone()));
    sleep(Duration::from_millis(300)).await;
    add(&db, "tea", json!({}), None).await.unwrap();
    sleep(Duration::from_millis(300)).await;
    let untouched: i64 =
        query_scalar("SELECT count(*) FROM jobs WHERE attempt = 0").fetch_one(&db).await.unwrap();
    assert_eq!(untouched, 0);
    stop.cancel();
    worker.await.unwrap().unwrap();
}
