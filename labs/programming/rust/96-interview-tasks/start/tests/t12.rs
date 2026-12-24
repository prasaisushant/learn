use std::time::Duration;
use tasks::t12::Kitchen;
use tokio::time::timeout;

const PATIENCE: Duration = Duration::from_secs(2);

#[tokio::test]
async fn it_cooks() {
    let kitchen = Kitchen::open();
    assert_eq!(kitchen.order(21).await, Some(42));
}

#[tokio::test]
async fn a_guest_who_leaves_does_not_stop_the_kitchen() {
    let kitchen = Kitchen::open();
    kitchen.hand_in(1).await;
    assert_eq!(kitchen.order(2).await, Some(4));
}

#[tokio::test]
async fn closing_finishes_everything_and_comes_to_an_end() {
    let kitchen = Kitchen::open();
    for number in 0..5 {
        kitchen.hand_in(number).await;
    }
    let cooked = timeout(PATIENCE, kitchen.close()).await.expect("it never closes");
    assert_eq!(cooked, 5);
}
