use axum::Router;
use axum::body::Body;
use axum::http::Request;
use futures::future::join_all;
use http_body_util::BodyExt;
use serde_json::{Value, json};
use tables::{Store, app};
use tower::ServiceExt;

const ME: &str = "Bearer harbour-token";
const OTHER: &str = "Bearer market-token";

fn service() -> Router {
    app(Store::new([("harbour-token", 1), ("market-token", 2)]))
}

async fn ask(app: &Router, method: &str, path: &str, token: &str, body: &str) -> (u16, Value) {
    let request = Request::builder()
        .method(method)
        .uri(path)
        .header("authorization", token)
        .header("content-type", "application/json")
        .body(Body::from(body.to_string()))
        .unwrap();
    let response = app.clone().oneshot(request).await.unwrap();
    let status = response.status().as_u16();
    let bytes = response.into_body().collect().await.unwrap().to_bytes();
    (
        status,
        serde_json::from_slice(&bytes).unwrap_or(Value::Null),
    )
}

const WISH: &str = r#"{"table": 4, "hour": 18}"#;

#[tokio::test]
async fn reserve_show_cancel() {
    let app = service();
    let expected = json!({"id": 1, "table": 4, "hour": 18});
    let created = ask(&app, "POST", "/reservations", ME, WISH).await;
    assert_eq!(created, (201, expected.clone()));
    assert_eq!(
        ask(&app, "GET", "/reservations/1", ME, "").await,
        (200, expected)
    );
    assert_eq!(ask(&app, "DELETE", "/reservations/1", ME, "").await.0, 204);
    assert_eq!(ask(&app, "GET", "/reservations/1", ME, "").await.0, 404);
    assert_eq!(ask(&app, "DELETE", "/reservations/1", ME, "").await.0, 404);
    assert_eq!(ask(&app, "POST", "/reservations", OTHER, WISH).await.0, 201);
}

#[tokio::test]
async fn nobody_gets_in_without_a_token() {
    let app = service();
    for (method, path) in [
        ("POST", "/reservations"),
        ("GET", "/reservations/1"),
        ("DELETE", "/reservations/1"),
    ] {
        for token in ["", "Bearer wrong", "harbour-token"] {
            let (status, body) = ask(&app, method, path, token, WISH).await;
            assert_eq!((status, &body["error"]), (401, &json!("no_token")));
        }
    }
    assert_eq!(ask(&app, "GET", "/live", "", "").await.0, 200);
}

#[tokio::test]
async fn foreign_reservations_are_invisible() {
    let app = service();
    ask(&app, "POST", "/reservations", ME, WISH).await;
    let nothing = ask(&app, "GET", "/reservations/77", OTHER, "").await;
    assert_eq!(nothing.0, 404);
    assert_eq!(
        ask(&app, "GET", "/reservations/1", OTHER, "").await,
        nothing
    );
    assert_eq!(
        ask(&app, "DELETE", "/reservations/1", OTHER, "").await,
        nothing
    );
    assert_eq!(ask(&app, "GET", "/reservations/1", ME, "").await.0, 200);
}

#[tokio::test]
async fn bad_input_has_our_form() {
    let app = service();
    for body in [
        r#"{"table": 0, "hour": 18}"#,
        r#"{"table": 13, "hour": 18}"#,
        r#"{"table": 4, "hour": 22}"#,
        r#"{"table": 4}"#,
        "oops",
    ] {
        let (status, answer) = ask(&app, "POST", "/reservations", ME, body).await;
        assert_eq!(
            (status, &answer["error"]),
            (422, &json!("bad_input")),
            "{body}"
        );
        assert!(answer["message"].is_string());
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn one_table_for_fifty_groups() {
    let app = service();
    let all = (0..50).map(|_| ask(&app, "POST", "/reservations", ME, WISH));
    let results = join_all(all).await;
    let won = results.iter().filter(|(status, _)| *status == 201).count();
    let taken = results.iter().filter(|(status, _)| *status == 409).count();
    assert_eq!((won, taken), (1, 49));
}
