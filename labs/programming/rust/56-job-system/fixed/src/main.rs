use anyhow::{Context, bail};
use nightshift::queue::{self, Job};
use nightshift::worker::{Settings, Work, run};
use serde_json::json;
use sqlx::postgres::PgPoolOptions;
use sqlx::{PgPool, PgTransaction};
use std::time::Duration;
use tokio::signal::unix::{SignalKind, signal};
use tokio_util::sync::CancellationToken;
use tracing::Level;

const HANDS: usize = 4;

struct Office;

impl Work for Office {
    async fn run(&self, job: &Job, work: &mut PgTransaction<'_>) -> anyhow::Result<()> {
        match job.kind.as_str() {
            "statement" => {
                let cafe = job.payload["cafe"].as_i64().context("no café")? as i32;
                let month = job.payload["month"].as_str().context("no month")?;
                tokio::time::sleep(Duration::from_millis(300)).await; // a lot to calculate
                if cafe == 13 {
                    bail!("the turnover of café 13 is missing");
                }
                let query = sqlx::query("INSERT INTO statements (cafe, month) VALUES ($1, $2)");
                query.bind(cafe).bind(month).execute(&mut **work).await?;
            }
            other => bail!("nobody here can do \"{other}\""),
        }
        Ok(())
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt()
        .without_time()
        .with_target(false)
        .with_ansi(false)
        .with_max_level(Level::WARN)
        .init();
    let url = std::env::var("DATABASE_URL").context("DATABASE_URL is missing")?;
    let db = PgPoolOptions::new().max_connections(2 * HANDS as u32 + 2).connect(&url).await?;
    sqlx::migrate!().run(&db).await?;

    let arguments: Vec<String> = std::env::args().skip(1).collect();
    match arguments.iter().map(String::as_str).collect::<Vec<_>>()[..] {
        ["order", month] => order(&db, month).await,
        ["work"] => {
            let stop = CancellationToken::new();
            let mut end = signal(SignalKind::terminate())?;
            let ending = stop.clone();
            tokio::spawn(async move {
                end.recv().await;
                ending.cancel();
            });
            let settings = Settings {
                hands: HANDS,
                lease: Duration::from_secs(2),
                look: Duration::from_millis(500),
                end: Duration::from_secs(10),
            };
            run(db, Office, settings, stop).await
        }
        ["look"] => look(&db).await,
        _ => bail!("usage: nightshift order MONTH | work | look"),
    }
}

/// One statement for each café. Whoever calls this twice does no harm.
async fn order(db: &PgPool, month: &str) -> anyhow::Result<()> {
    let mut all = db.begin().await?;
    let mut new = 0;
    for cafe in 1..=40 {
        let key = format!("statement {month} {cafe}");
        let payload = json!({ "cafe": cafe, "month": month });
        new += queue::add(&mut *all, "statement", payload, Some(&key)).await?.iter().count();
    }
    all.commit().await?;
    println!("{new} new jobs");
    Ok(())
}

async fn look(db: &PgPool) -> anyhow::Result<()> {
    let states: Vec<(String, i64)> =
        sqlx::query_as("SELECT state, count(*) FROM jobs GROUP BY state ORDER BY state")
            .fetch_all(db)
            .await?;
    let (all, different): (i64, i64) =
        sqlx::query_as("SELECT count(*), count(DISTINCT (cafe, month)) FROM statements")
            .fetch_one(db)
            .await?;
    println!("jobs: {states:?}, statements: {all}, of these different: {different}");
    Ok(())
}
