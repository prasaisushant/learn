pub mod config;
pub mod pool;
pub mod proxy;

use anyhow::Context;
use arc_swap::ArcSwap;
use config::Config;
use http_body_util::{BodyExt, Empty};
use hyper::service::service_fn;
use hyper::{Request, server::conn::http1};
use hyper_util::client::legacy::Client;
use hyper_util::rt::{TokioExecutor, TokioIo, TokioTimer};
use hyper_util::server::graceful::GracefulShutdown;
use pool::Pool;
use proxy::Caller;
use std::convert::Infallible;
use std::net::SocketAddr;
use std::sync::Arc;
use std::time::Duration;
use tokio::net::TcpListener;
use tokio::sync::{Semaphore, watch};
use tokio::task::{JoinHandle, JoinSet};
use tokio::time::{sleep, timeout};

/// Everything that a reload changes, exchanged as a whole.
pub struct Settings {
    pub config: Config,
    pub pool: Pool,
    pub places: Arc<Semaphore>,
}

impl Settings {
    fn new(config: Config, old: Option<&Settings>) -> Self {
        let pool = Pool::new(&config.backends, old.map(|o| &o.pool));
        let places = Arc::new(Semaphore::new(config.max_in_flight));
        Settings {
            config,
            pool,
            places,
        }
    }
}

pub struct Doorman {
    pub address: SocketAddr,
    current: Arc<ArcSwap<Settings>>,
    stop: watch::Sender<bool>,
    work: JoinHandle<()>,
}

impl Doorman {
    pub async fn start(config: Config) -> anyhow::Result<Self> {
        config.check()?;
        let listener = TcpListener::bind(config.listen)
            .await
            .with_context(|| format!("{} is not free", config.listen))?;
        let address = listener.local_addr()?;
        let current = Arc::new(ArcSwap::from_pointee(Settings::new(config, None)));
        let (stop, stopped) = watch::channel(false);
        let work = tokio::spawn(serve(listener, current.clone(), stopped));
        Ok(Doorman {
            address,
            current,
            stop,
            work,
        })
    }

    pub fn settings(&self) -> Arc<Settings> {
        self.current.load_full()
    }

    pub fn reload(&self, config: Config) -> anyhow::Result<()> {
        config.check()?;
        let old = self.current.load_full();
        anyhow::ensure!(
            config.listen == old.config.listen,
            "the address can only be changed by a restart"
        );
        self.current
            .store(Arc::new(Settings::new(config, Some(&old))));
        Ok(())
    }

    /// Lets nobody in any more, and waits until all guests have been served.
    pub async fn stop(self, longest: Duration) -> anyhow::Result<()> {
        self.stop.send_replace(true);
        timeout(longest, self.work)
            .await
            .context("some guests were still there")??;
        Ok(())
    }
}

async fn serve(
    listener: TcpListener,
    current: Arc<ArcSwap<Settings>>,
    mut stopped: watch::Receiver<bool>,
) {
    let caller: Caller = Client::builder(TokioExecutor::new())
        .pool_timer(TokioTimer::new())
        .build_http();
    let checks = tokio::spawn(check_health(current.clone(), caller.clone()));
    let open = GracefulShutdown::new();
    loop {
        let (stream, guest) = tokio::select! {
            accepted = listener.accept() => match accepted {
                Ok(accepted) => accepted,
                Err(error) => {
                    // For example "too many open files". It does not help to try at once.
                    tracing::error!(%error, "nobody can come in");
                    sleep(Duration::from_millis(100)).await;
                    continue;
                }
            },
            _ = stopped.changed() => break,
        };
        let _ = stream.set_nodelay(true);
        let (current, caller) = (current.clone(), caller.clone());
        let service = service_fn(move |request| {
            let (settings, caller) = (current.load_full(), caller.clone());
            async move { Ok::<_, Infallible>(proxy::handle(settings, caller, guest, request).await) }
        });
        let connection = http1::Builder::new()
            .timer(TokioTimer::new())
            .header_read_timeout(Duration::from_secs(10))
            .serve_connection(TokioIo::new(stream), service);
        let connection = open.watch(connection);
        tokio::spawn(async move {
            if let Err(error) = connection.await {
                tracing::debug!(%error, "connection ended");
            }
        });
    }
    drop(listener);
    checks.abort();
    open.shutdown().await;
}

async fn check_health(current: Arc<ArcSwap<Settings>>, caller: Caller) {
    loop {
        let settings = current.load_full();
        let pause = Duration::from_millis(settings.config.check_ms);
        let mut round = JoinSet::new();
        for backend in settings.pool.backends().iter().cloned() {
            let caller = caller.clone();
            round.spawn(async move {
                let body = Empty::new().map_err(|never| match never {}).boxed();
                let request = Request::get(format!("http://{}/health", backend.address))
                    .body(body)
                    .expect("a valid request");
                let answer = timeout(pause, caller.request(request)).await;
                backend.report(matches!(answer, Ok(Ok(answer)) if answer.status().is_success()));
            });
        }
        round.join_all().await;
        sleep(pause).await;
    }
}
