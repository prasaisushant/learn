use kube::CustomResource;
use schemars::JsonSchema;
use serde::{Deserialize, Serialize};

/// What a person writes on the slip.
#[derive(CustomResource, Clone, Debug, Deserialize, Serialize, JsonSchema)]
#[kube(group = "shop.example.com", version = "v1", kind = "Cafe", plural = "cafes", namespaced)]
#[kube(status = "CafeStatus")]
#[kube(printcolumn = r#"{"name": "Tills", "type": "integer", "jsonPath": ".spec.tills"}"#)]
#[kube(printcolumn = r#"{"name": "Ready", "type": "integer", "jsonPath": ".status.ready"}"#)]
#[serde(rename_all = "camelCase")]
pub struct CafeSpec {
    /// The number of tills.
    #[schemars(range(min = 1, max = 10))]
    pub tills: i32,
    pub image: String,
    /// A closed café has no tills, but it keeps everything else.
    #[serde(default)]
    pub closed: bool,
}

/// What the steward has seen.
#[derive(Clone, Debug, Default, Deserialize, Serialize, JsonSchema, PartialEq)]
#[serde(rename_all = "camelCase")]
pub struct CafeStatus {
    pub ready: i32,
    /// To which version of the slip this belongs.
    pub observed_generation: Option<i64>,
}
