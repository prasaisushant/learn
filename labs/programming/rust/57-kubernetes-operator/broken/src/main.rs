use kube::{Client, CustomResourceExt};
use steward::{cafe::Cafe, control};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    if std::env::args().nth(1).as_deref() == Some("crd") {
        // JSON is also valid YAML.
        println!("{}", serde_json::to_string_pretty(&Cafe::crd())?);
        return Ok(());
    }
    tracing_subscriber::fmt().without_time().with_target(false).with_ansi(false).init();
    let client = Client::try_default().await?;
    tracing::info!("the steward is at work");
    control::run(client).await;
    tracing::info!("good night");
    Ok(())
}
