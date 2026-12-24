//! The steward against a false API server. It notes every wish, and nods.
use axum::extract::{Request, State};
use axum::{Json, Router};
use k8s_openapi::api::apps::v1::{Deployment, DeploymentStatus};
use kube::{Client, Config};
use serde_json::{Value, json};
use std::sync::{Arc, Mutex};
use steward::cafe::{Cafe, CafeStatus};
use steward::{control::reconcile, wanted};

fn cafe(closed: bool) -> Cafe {
    let slip = json!({
        "apiVersion": "shop.example.com/v1",
        "kind": "Cafe",
        "metadata": {
            "name": "airport", "namespace": "default", "uid": "u-1", "generation": 3,
            "finalizers": ["shop.example.com/farewell"],
        },
        "spec": { "tills": 2, "image": "nginx:1.29", "closed": closed },
    });
    serde_json::from_value(slip).unwrap()
}

/// Method and path of a wish, and what was in it.
type Wishes = Arc<Mutex<Vec<(String, Value)>>>;

async fn note(State(wishes): State<Wishes>, request: Request) -> Json<Value> {
    let wish = format!("{} {}", request.method(), request.uri().path().rsplit('/').next().unwrap());
    let path = request.uri().path().to_owned();
    let query = request.uri().query().unwrap_or_default().to_owned();
    let body = axum::body::to_bytes(request.into_body(), 1 << 20).await.unwrap();
    let body: Value = serde_json::from_slice(&body).unwrap();
    let wish = if path.contains("/deployments/") {
        assert!(query.contains("fieldManager=steward"), "{query}");
        "Deployment".into()
    } else if path.contains("/services/") {
        "Service".into()
    } else if path.contains("/configmaps/") {
        "ConfigMap".into()
    } else {
        wish
    };
    wishes.lock().unwrap().push((wish.clone(), body.clone()));
    let mut answer = if path.contains("/cafes/") { serde_json::to_value(cafe(false)).unwrap() } else { body };
    if wish == "Deployment" {
        answer["status"] = json!({ "readyReplicas": 1 });
    }
    Json(answer)
}

/// Lets the steward look once. Gives what it wanted from the server.
async fn look(cafe: Cafe) -> Vec<(String, Value)> {
    let wishes = Wishes::default();
    let app = Router::new().fallback(note).with_state(wishes.clone());
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let url = format!("http://{}", listener.local_addr().unwrap()).parse().unwrap();
    tokio::spawn(async { axum::serve(listener, app).await.unwrap() });
    let client = Client::try_from(Config::new(url)).unwrap();
    reconcile(Arc::new(cafe), Arc::new(client)).await.unwrap();
    std::mem::take(&mut *wishes.lock().unwrap())
}

fn names(wishes: &[(String, Value)]) -> Vec<&str> {
    wishes.iter().map(|(wish, _)| wish.as_str()).collect()
}

#[test]
fn as_many_tills_as_on_the_slip() {
    let replicas = |cafe: &Cafe| wanted::deployment(cafe).spec.replicas;
    assert_eq!(replicas(&cafe(false)), Some(2));
    assert_eq!(replicas(&cafe(true)), Some(0));
}

#[test]
fn everything_belongs_to_the_cafe() {
    let cafe = cafe(false);
    for meta in [wanted::deployment(&cafe).metadata, wanted::service(&cafe).metadata] {
        let owner = &meta.owner_references.expect("nobody would clear it away")[0];
        assert_eq!((owner.kind.as_str(), owner.uid.as_str(), owner.controller), ("Cafe", "u-1", Some(true)));
    }
    assert_eq!(wanted::farewell(&cafe).metadata.owner_references, None);
}

#[test]
fn the_status_says_what_is_there() {
    let mut seen = Deployment::default();
    assert_eq!(wanted::status(&cafe(false), &seen), CafeStatus { ready: 0, observed_generation: Some(3) });
    seen.status = Some(DeploymentStatus { ready_replicas: Some(2), ..Default::default() });
    assert_eq!(wanted::status(&cafe(false), &seen).ready, 2);
}

#[tokio::test]
async fn it_makes_everything_and_reports() {
    let wishes = look(cafe(false)).await;
    assert_eq!(names(&wishes), ["Deployment", "Service", "PATCH status"]);
    assert_eq!(wishes[2].1, json!({ "status": { "ready": 1, "observedGeneration": 3 } }));
}

/// Each change of the status wakes the steward up again. If it always wrote, it would never sleep.
#[tokio::test]
async fn nothing_new_means_no_report() {
    let mut cafe = cafe(false);
    cafe.status = Some(CafeStatus { ready: 1, observed_generation: Some(3) });
    assert_eq!(names(&look(cafe).await), ["Deployment", "Service"]);
}

#[tokio::test]
async fn first_the_promise_then_the_work() {
    let mut cafe = cafe(false);
    cafe.metadata.finalizers = None;
    let wishes = look(cafe).await;
    assert_eq!(names(&wishes), ["PATCH airport"]);
    assert!(wishes[0].1.to_string().contains("shop.example.com/farewell"));
}

#[tokio::test]
async fn a_farewell_and_nothing_else() {
    let mut slip = serde_json::to_value(cafe(false)).unwrap();
    slip["metadata"]["deletionTimestamp"] = json!("2027-01-05T03:00:00Z");
    let wishes = look(serde_json::from_value(slip).unwrap()).await;
    assert_eq!(names(&wishes), ["ConfigMap", "PATCH airport"]);
    assert!(wishes[0].1["data"]["spec"].as_str().unwrap().contains("nginx:1.29"));
}
