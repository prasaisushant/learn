//! A small bank for coffee points.

use sqlx::PgPool;
use std::collections::HashMap;

#[derive(Debug, Clone, PartialEq, sqlx::FromRow)]
pub struct Transfer {
    pub sender: i32,
    pub receiver: i32,
    pub points: i32,
}

#[derive(Debug, PartialEq)]
pub enum Outcome {
    Done,
    /// A transfer with this key has already been done. Nothing has changed.
    KnownAlready,
    NotEnough,
    /// Sender or receiver do not exist.
    NobodyThere,
    /// Zero or fewer points, or from somebody to themselves.
    Nonsense,
}

/// Opens an account. `false` if the number is taken.
pub async fn open(pool: &PgPool, customer: i32, points: i32) -> Result<bool, sqlx::Error> {
    let added =
        sqlx::query("INSERT INTO customers (id, points) VALUES ($1, $2) ON CONFLICT DO NOTHING")
            .bind(customer)
            .bind(points)
            .execute(pool)
            .await?;
    Ok(added.rows_affected() == 1)
}

pub async fn balance(pool: &PgPool, customer: i32) -> Result<Option<i32>, sqlx::Error> {
    sqlx::query_scalar("SELECT points FROM customers WHERE id = $1")
        .bind(customer)
        .fetch_optional(pool)
        .await
}

pub async fn transfer(pool: &PgPool, key: &str, wish: &Transfer) -> Result<Outcome, sqlx::Error> {
    if wish.points <= 0 || wish.sender == wish.receiver {
        return Ok(Outcome::Nonsense);
    }
    let mut tx = pool.begin().await?;

    // Both rows, always in the order of the numbers. So there is no circle.
    let locked: Vec<(i32, i32)> = sqlx::query_as(
        "SELECT id, points FROM customers WHERE id = ANY($1) ORDER BY id FOR UPDATE",
    )
    .bind(vec![wish.sender, wish.receiver])
    .fetch_all(&mut *tx)
    .await?;
    let accounts: HashMap<i32, i32> = locked.into_iter().collect();
    let (Some(&there), true) = (
        accounts.get(&wish.sender),
        accounts.contains_key(&wish.receiver),
    ) else {
        return Ok(Outcome::NobodyThere);
    };

    // First the key, so that a repetition is recognised even if the points are gone by now.
    let new = sqlx::query(
        "INSERT INTO transfers (key, sender, receiver, points) VALUES ($1, $2, $3, $4)
         ON CONFLICT (key) DO NOTHING",
    )
    .bind(key)
    .bind(wish.sender)
    .bind(wish.receiver)
    .bind(wish.points)
    .execute(&mut *tx)
    .await?;
    if new.rows_affected() == 0 {
        return Ok(Outcome::KnownAlready);
    }
    if there < wish.points {
        return Ok(Outcome::NotEnough);
    }
    for (customer, change) in [(wish.sender, -wish.points), (wish.receiver, wish.points)] {
        sqlx::query("UPDATE customers SET points = points + $2 WHERE id = $1")
            .bind(customer)
            .bind(change)
            .execute(&mut *tx)
            .await?;
    }
    tx.commit().await?;
    Ok(Outcome::Done)
}

/// The newest transfers of a customer, at most `limit`, the newest first.
pub async fn history(
    pool: &PgPool,
    customer: i32,
    limit: i64,
) -> Result<Vec<Transfer>, sqlx::Error> {
    sqlx::query_as(
        "SELECT sender, receiver, points FROM transfers
         WHERE sender = $1 OR receiver = $1 ORDER BY id DESC LIMIT $2",
    )
    .bind(customer)
    .bind(limit)
    .fetch_all(pool)
    .await
}
