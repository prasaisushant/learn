use tables::{Store, app};

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let store = Store::new([("harbour-token", 1), ("market-token", 2)]);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    println!("http://{}", listener.local_addr()?);
    axum::serve(listener, app(store))
        .with_graceful_shutdown(async {
            tokio::signal::ctrl_c()
                .await
                .expect("signals are available")
        })
        .await
}
