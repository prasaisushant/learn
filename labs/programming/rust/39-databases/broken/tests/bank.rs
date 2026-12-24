use futures::future::{join_all, try_join_all};
use points::{Outcome, Transfer, balance, history, open, transfer};
use sqlx::PgPool;

fn wish(sender: i32, receiver: i32, points: i32) -> Transfer {
    Transfer {
        sender,
        receiver,
        points,
    }
}

async fn accounts(pool: &PgPool, points: &[i32]) {
    for (id, &points) in (1..).zip(points) {
        assert!(open(pool, id, points).await.unwrap());
    }
}

async fn all(pool: &PgPool) -> Vec<i32> {
    let query = sqlx::query_scalar("SELECT points FROM customers ORDER BY id");
    query.fetch_all(pool).await.unwrap()
}

#[sqlx::test]
async fn open_and_balance(pool: PgPool) {
    assert!(open(&pool, 1, 100).await.unwrap());
    assert!(!open(&pool, 1, 999).await.unwrap(), "the number is taken");
    assert_eq!(balance(&pool, 1).await.unwrap(), Some(100));
    assert_eq!(balance(&pool, 2).await.unwrap(), None);
}

#[sqlx::test]
async fn transfers(pool: PgPool) {
    accounts(&pool, &[100, 0]).await;
    for (key, wish, expected) in [
        ("a", wish(1, 2, 60), Outcome::Done),
        ("a", wish(1, 2, 60), Outcome::KnownAlready),
        ("b", wish(1, 2, 60), Outcome::NotEnough),
        ("c", wish(1, 9, 1), Outcome::NobodyThere),
        ("d", wish(9, 1, 1), Outcome::NobodyThere),
        ("e", wish(1, 1, 1), Outcome::Nonsense),
        ("f", wish(1, 2, 0), Outcome::Nonsense),
        ("g", wish(1, 2, -5), Outcome::Nonsense),
    ] {
        assert_eq!(
            transfer(&pool, key, &wish).await.unwrap(),
            expected,
            "{key}"
        );
    }
    assert_eq!(all(&pool).await, [40, 60]);
}

#[sqlx::test]
async fn a_failed_transfer_does_not_use_up_its_key(pool: PgPool) {
    accounts(&pool, &[10, 100]).await;
    let big = wish(1, 2, 50);
    assert_eq!(
        transfer(&pool, "a", &big).await.unwrap(),
        Outcome::NotEnough
    );
    transfer(&pool, "b", &wish(2, 1, 90)).await.unwrap();
    assert_eq!(transfer(&pool, "a", &big).await.unwrap(), Outcome::Done);
}

#[sqlx::test]
async fn newest_first(pool: PgPool) {
    accounts(&pool, &[100, 100, 100]).await;
    for (key, wish) in [
        ("a", wish(1, 2, 1)),
        ("b", wish(2, 3, 2)),
        ("c", wish(3, 1, 3)),
    ] {
        transfer(&pool, key, &wish).await.unwrap();
    }
    assert_eq!(
        history(&pool, 1, 10).await.unwrap(),
        [wish(3, 1, 3), wish(1, 2, 1)]
    );
    assert_eq!(history(&pool, 3, 1).await.unwrap(), [wish(3, 1, 3)]);
}

#[sqlx::test]
async fn nobody_goes_below_zero(pool: PgPool) {
    accounts(&pool, &[100, 0]).await;
    let keys: Vec<String> = (0..50).map(|n| n.to_string()).collect();
    let wish = wish(1, 2, 60);
    let results = join_all(keys.iter().map(|key| transfer(&pool, key, &wish))).await;
    let done = results
        .iter()
        .filter(|r| matches!(r, Ok(Outcome::Done)))
        .count();
    assert_eq!(done, 1);
    assert_eq!(all(&pool).await, [40, 60]);
}

#[sqlx::test]
async fn the_same_key_at_the_same_time(pool: PgPool) {
    accounts(&pool, &[100, 0]).await;
    let wish = wish(1, 2, 10);
    let results = try_join_all((0..20).map(|_| transfer(&pool, "a", &wish)))
        .await
        .unwrap();
    let done = results.iter().filter(|r| **r == Outcome::Done).count();
    assert_eq!(done, 1);
    assert_eq!(all(&pool).await, [90, 10]);
}

#[sqlx::test]
async fn there_and_back(pool: PgPool) {
    accounts(&pool, &[1000, 1000]).await;
    let keys: Vec<String> = (0..100).map(|n| n.to_string()).collect();
    let wishes = [wish(1, 2, 1), wish(2, 1, 1)];
    let all_of_them = keys
        .iter()
        .enumerate()
        .map(|(n, key)| transfer(&pool, key, &wishes[n % 2]));
    let results = try_join_all(all_of_them).await;
    assert!(results.is_ok(), "{}", results.unwrap_err());
    assert_eq!(all(&pool).await, [1000, 1000]);
}
