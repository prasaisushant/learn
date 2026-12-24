use crate::Settings;
use http_body_util::combinators::BoxBody;
use http_body_util::{BodyExt, Empty, Full};
use hyper::body::{Body, Bytes, Frame, Incoming, SizeHint};
use hyper::header::{HeaderMap, HeaderName, HeaderValue};
use hyper::{Request, Response, StatusCode, Uri, Version};
use hyper_util::client::legacy::{Client, connect::HttpConnector};
use std::net::SocketAddr;
use std::pin::Pin;
use std::sync::Arc;
use std::task::{Context, Poll};
use std::time::Duration;
use tokio::sync::OwnedSemaphorePermit;
use tokio::time::timeout;

pub type AnyBody = BoxBody<Bytes, hyper::Error>;
pub type Caller = Client<HttpConnector, AnyBody>;

/// These concern only one connection, and must not be passed on.
const ONE_HOP: [&str; 8] = [
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
];

/// The answer of a backend. As long as it flows, the place is taken.
struct Tracked {
    inner: Incoming,
    _place: OwnedSemaphorePermit,
}

impl Body for Tracked {
    type Data = Bytes;
    type Error = hyper::Error;

    fn poll_frame(
        mut self: Pin<&mut Self>,
        cx: &mut Context,
    ) -> Poll<Option<Result<Frame<Bytes>, hyper::Error>>> {
        Pin::new(&mut self.inner).poll_frame(cx)
    }

    fn is_end_stream(&self) -> bool {
        self.inner.is_end_stream()
    }

    fn size_hint(&self) -> SizeHint {
        self.inner.size_hint()
    }
}

pub fn text(status: StatusCode, text: &'static str) -> Response<AnyBody> {
    let mut answer = Response::new(Full::from(text).map_err(|never| match never {}).boxed());
    *answer.status_mut() = status;
    if status == StatusCode::SERVICE_UNAVAILABLE {
        answer
            .headers_mut()
            .insert("retry-after", HeaderValue::from_static("1"));
    }
    answer
}

fn clean(headers: &mut HeaderMap) {
    // "Connection: x-something" names further headers of this kind.
    let named: Vec<HeaderName> = headers
        .get_all("connection")
        .iter()
        .filter_map(|value| value.to_str().ok())
        .flat_map(|value| value.split(','))
        .filter_map(|name| name.trim().parse().ok())
        .collect();
    for name in named {
        headers.remove(name);
    }
    for name in ONE_HOP {
        headers.remove(name);
    }
}

pub async fn handle(
    settings: Arc<Settings>,
    caller: Caller,
    guest: SocketAddr,
    request: Request<Incoming>,
) -> Response<AnyBody> {
    let Ok(place) = settings.places.clone().try_acquire_owned() else {
        return text(
            StatusCode::SERVICE_UNAVAILABLE,
            "full, please come back in a second\n",
        );
    };
    let limit = Duration::from_millis(settings.config.answer_ms);
    let (mut parts, body) = request.into_parts();
    clean(&mut parts.headers);
    parts.version = Version::HTTP_11;
    let from = match parts
        .headers
        .get("x-forwarded-for")
        .and_then(|v| v.to_str().ok())
    {
        Some(earlier) => format!("{earlier}, {}", guest.ip()),
        None => guest.ip().to_string(),
    };
    parts.headers.insert(
        "x-forwarded-for",
        from.parse().expect("an address is a valid header"),
    );

    // Only what has no body can be sent a second time: we do not keep the body.
    let mut again = body.is_end_stream();
    let mut body = Some(body.boxed());
    let mut not = None;
    loop {
        let Some(lease) = settings.pool.pick(not) else {
            return text(StatusCode::BAD_GATEWAY, "nobody there\n");
        };
        let backend = lease.backend().clone();
        let path = parts.uri.path_and_query().map_or("/", |p| p.as_str());
        let mut parts_now = parts.clone();
        parts_now.uri = Uri::builder()
            .scheme("http")
            .authority(backend.address.to_string())
            .path_and_query(path)
            .build()
            .expect("all parts are valid");
        let body_now = body
            .take()
            .unwrap_or_else(|| Empty::new().map_err(|never| match never {}).boxed());

        match timeout(
            limit,
            caller.request(Request::from_parts(parts_now, body_now)),
        )
        .await
        {
            Ok(Ok(mut answer)) => {
                backend.report(true);
                clean(answer.headers_mut());
                lease.done();
                return answer.map(|inner| {
                    Tracked {
                        inner,
                        _place: place,
                    }
                    .boxed()
                });
            }
            Ok(Err(error)) => {
                backend.report(false);
                lease.done();
                tracing::info!(backend = %backend.address, %error, "failed");
                // Never reached: harmless. Otherwise only if asking twice changes nothing.
                if again && (error.is_connect() || parts.method.is_idempotent()) {
                    again = false;
                    not = Some(backend.address);
                    continue;
                }
                return text(StatusCode::BAD_GATEWAY, "the backend has failed\n");
            }
            Err(_) => {
                backend.report(false);
                lease.done();
                if again {
                    again = false;
                    not = Some(backend.address);
                    continue;
                }
                return text(StatusCode::GATEWAY_TIMEOUT, "the backend is too slow\n");
            }
        }
    }
}
