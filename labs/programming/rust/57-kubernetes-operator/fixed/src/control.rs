use crate::cafe::Cafe;
use crate::wanted;
use futures::StreamExt;
use k8s_openapi::api::apps::v1::Deployment;
use kube::api::{Patch, PatchParams};
use kube::runtime::controller::{Action, Controller};
use kube::runtime::finalizer::{self, Event, finalizer};
use kube::runtime::watcher;
use kube::{Api, Client, Resource, ResourceExt};
use serde::{Serialize, de::DeserializeOwned};
use serde_json::json;
use std::fmt::Debug;
use std::sync::Arc;
use std::time::Duration;

const NAME: &str = "steward";
const FAREWELL: &str = "shop.example.com/farewell";

#[derive(Debug, thiserror::Error)]
pub enum Error {
    #[error(transparent)]
    Kube(#[from] kube::Error),
    #[error("finalizer: {0}")]
    Finalizer(#[source] Box<finalizer::Error<Error>>),
}

/// Runs until the program gets a signal to end.
pub async fn run(client: Client) {
    let cafes: Api<Cafe> = Api::all(client.clone());
    let deployments: Api<Deployment> = Api::all(client.clone());
    Controller::new(cafes, watcher::Config::default())
        .owns(deployments, watcher::Config::default())
        .shutdown_on_signal()
        .run(reconcile, on_error, Arc::new(client))
        .for_each(|result| async {
            if let Err(error) = result {
                tracing::debug!(%error);
            }
        })
        .await;
}

/// Makes the world as it is on the slip. Knows nothing of what has happened, only what should be.
pub async fn reconcile(cafe: Arc<Cafe>, client: Arc<Client>) -> Result<Action, Error> {
    let namespace = cafe.namespace().expect("a café has a namespace");
    let cafes: Api<Cafe> = Api::namespaced((*client).clone(), &namespace);
    let result = finalizer(&cafes, FAREWELL, cafe, |event| async {
        match event {
            Event::Apply(cafe) => make_true(&client, &cafe).await,
            Event::Cleanup(cafe) => say_goodbye(&client, &cafe).await,
        }
    });
    result.await.map_err(|error| Error::Finalizer(Box::new(error)))
}

async fn make_true(client: &Client, cafe: &Cafe) -> Result<Action, Error> {
    let seen = apply(client, &wanted::deployment(cafe)).await?;
    apply(client, &wanted::service(cafe)).await?;

    let status = wanted::status(cafe, &seen);
    if cafe.status.as_ref() != Some(&status) {
        let namespace = cafe.namespace().expect("a café has a namespace");
        let cafes: Api<Cafe> = Api::namespaced(client.clone(), &namespace);
        let patch = Patch::Merge(json!({ "status": status }));
        cafes.patch_status(&cafe.name_any(), &PatchParams::default(), &patch).await?;
        tracing::info!(cafe = cafe.name_any(), ready = status.ready, wanted = cafe.spec.tills, "seen");
    }
    // Everything that changes wakes us up. This is only the safety net.
    Ok(Action::requeue(Duration::from_secs(300)))
}

async fn say_goodbye(client: &Client, cafe: &Cafe) -> Result<Action, Error> {
    apply(client, &wanted::farewell(cafe)).await?;
    tracing::info!(cafe = cafe.name_any(), "closed for good, its slip is saved");
    Ok(Action::await_change())
}

/// "I want these fields like this." The server works out what is to be done. Gives what is there now.
async fn apply<K>(client: &Client, wanted: &K) -> Result<K, Error>
where
    K: Resource<Scope = k8s_openapi::NamespaceResourceScope, DynamicType = ()>,
    K: Clone + Debug + Serialize + DeserializeOwned,
{
    let namespace = wanted.meta().namespace.as_deref().expect("set in wanted.rs");
    let api: Api<K> = Api::namespaced(client.clone(), namespace);
    let how = PatchParams::apply(NAME).force();
    Ok(api.patch(&wanted.name_any(), &how, &Patch::Apply(wanted)).await?)
}

fn on_error(cafe: Arc<Cafe>, error: &Error, _: Arc<Client>) -> Action {
    tracing::warn!(cafe = cafe.name_any(), %error, "trying again");
    Action::requeue(Duration::from_secs(5))
}
