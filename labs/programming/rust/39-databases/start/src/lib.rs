//! A small bank for coffee points.

use sqlx::PgPool;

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
    todo!("part 1: {customer} {points} {pool:?}")
}

pub async fn balance(pool: &PgPool, customer: i32) -> Result<Option<i32>, sqlx::Error> {
    todo!("part 2: {customer} {pool:?}")
}

pub async fn transfer(pool: &PgPool, key: &str, wish: &Transfer) -> Result<Outcome, sqlx::Error> {
    todo!("part 3: {key} {wish:?} {pool:?}")
}

/// The newest transfers of a customer, at most `limit`, the newest first.
pub async fn history(
    pool: &PgPool,
    customer: i32,
    limit: i64,
) -> Result<Vec<Transfer>, sqlx::Error> {
    todo!("part 4: {customer} {limit} {pool:?}")
}
