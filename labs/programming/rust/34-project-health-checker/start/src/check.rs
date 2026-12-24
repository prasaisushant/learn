//! Tries one address once.

use crate::config::Target;
use std::time::Duration;

/// Gives the time that it took, or a short text with the reason.
pub async fn check(target: &Target, limit: Duration) -> Result<Duration, String> {
    todo!("step 3: {target:?} within {limit:?}")
}
