//! From the slip to the wanted world. No network, so everything here can be tested at once.
use crate::cafe::{Cafe, CafeStatus};
use k8s_openapi::api::apps::v1::Deployment;
use k8s_openapi::api::core::v1::{ConfigMap, Service};
use kube::{Resource, ResourceExt};
use serde_json::{Value, from_value, json};

/// The same for all things that belong to this café.
fn head(cafe: &Cafe) -> Value {
    json!({
        "name": format!("{}-till", cafe.name_any()),
        "namespace": cafe.namespace(),
        "labels": { "app.kubernetes.io/managed-by": "steward", "cafe": cafe.name_any() },
        // If the café is deleted, Kubernetes clears these things away too.
        "ownerReferences": [cafe.controller_owner_ref(&())],
    })
}

pub fn deployment(cafe: &Cafe) -> Deployment {
    let labels = json!({ "cafe": cafe.name_any() });
    let wanted = json!({
        "metadata": {
            "name": format!("{}-till", cafe.name_any()),
            "namespace": cafe.namespace(),
            "labels": { "app.kubernetes.io/managed-by": "steward", "cafe": cafe.name_any() },
        },
        "spec": {
            "replicas": if cafe.spec.closed { 0 } else { cafe.spec.tills },
            "selector": { "matchLabels": labels },
            "template": {
                "metadata": { "labels": labels },
                "spec": { "containers": [{
                    "name": "till",
                    "image": cafe.spec.image,
                    "ports": [{ "containerPort": 80 }],
                }]},
            },
        },
    });
    from_value(wanted).expect("a valid Deployment")
}

pub fn service(cafe: &Cafe) -> Service {
    let wanted = json!({
        "metadata": head(cafe),
        "spec": { "selector": { "cafe": cafe.name_any() }, "ports": [{ "port": 80 }] },
    });
    from_value(wanted).expect("a valid Service")
}

/// What remains of a café that has been deleted. On purpose without an owner.
pub fn farewell(cafe: &Cafe) -> ConfigMap {
    let wanted = json!({
        "metadata": { "name": format!("{}-farewell", cafe.name_any()), "namespace": cafe.namespace() },
        "data": { "spec": serde_json::to_string(&cafe.spec).expect("our own type") },
    });
    from_value(wanted).expect("a valid ConfigMap")
}

pub fn status(cafe: &Cafe, seen: &Deployment) -> CafeStatus {
    let ready = seen.status.as_ref().and_then(|status| status.ready_replicas).unwrap_or(0);
    CafeStatus { ready, observed_generation: cafe.metadata.generation }
}
