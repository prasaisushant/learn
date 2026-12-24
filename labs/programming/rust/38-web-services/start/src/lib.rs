//! Reservations for the tables of a café.

use axum::extract::{FromRequest, FromRequestParts, Path, Request, State};
use axum::http::{StatusCode, header::AUTHORIZATION, request::Parts};
use axum::response::{IntoResponse, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use std::collections::{BTreeMap, HashMap};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

/// A checked customer. Only a valid token leads to one.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Customer(u32);

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Wish {
    pub table: u8,
    pub hour: u8,
}

#[derive(Debug, Clone, Serialize)]
pub struct Reservation {
    pub id: u32,
    pub table: u8,
    pub hour: u8,
}

/// Everything that can go wrong, in the form that a caller sees.
#[derive(Debug, PartialEq)]
pub enum ApiError {
    NoToken,
    NotFound,
    BadInput(String),
    Taken,
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, code, message) = match self {
            ApiError::NoToken => (
                StatusCode::UNAUTHORIZED,
                "no_token",
                "a valid token is needed".to_string(),
            ),
            ApiError::NotFound => (
                StatusCode::NOT_FOUND,
                "not_found",
                "there is no such reservation".to_string(),
            ),
            ApiError::BadInput(why) => (StatusCode::UNPROCESSABLE_ENTITY, "bad_input", why),
            ApiError::Taken => (
                StatusCode::CONFLICT,
                "taken",
                "this table is taken at this hour".to_string(),
            ),
        };
        let body = Json(serde_json::json!({ "error": code, "message": message }));
        (status, body).into_response()
    }
}

#[derive(Default)]
struct Book {
    last_id: u32,
    entries: BTreeMap<u32, (Customer, Reservation)>,
}

/// All reservations. Cheap to clone.
#[derive(Clone)]
pub struct Store {
    tokens: Arc<HashMap<String, Customer>>,
    book: Arc<Mutex<Book>>,
}

impl Store {
    pub fn new<'a>(tokens: impl IntoIterator<Item = (&'a str, u32)>) -> Self {
        let tokens = tokens
            .into_iter()
            .map(|(token, id)| (token.to_string(), Customer(id)))
            .collect();
        Store {
            tokens: Arc::new(tokens),
            book: Arc::default(),
        }
    }

    fn book(&self) -> MutexGuard<'_, Book> {
        self.book.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn customer(&self, token: &str) -> Option<Customer> {
        self.tokens.get(token).copied()
    }

    /// Looks and enters under one lock.
    fn reserve(&self, owner: Customer, wish: &Wish) -> Result<Reservation, ApiError> {
        todo!("rule 3: {owner:?} {wish:?} {}", self.book().last_id)
    }

    fn show(&self, asked_by: Customer, id: u32) -> Result<Reservation, ApiError> {
        todo!("rule 4: {asked_by:?} {id}")
    }

    fn cancel(&self, asked_by: Customer, id: u32) -> Result<(), ApiError> {
        todo!("rule 4: {asked_by:?} {id}")
    }
}

impl FromRequestParts<Store> for Customer {
    type Rejection = ApiError;
    async fn from_request_parts(parts: &mut Parts, store: &Store) -> Result<Self, ApiError> {
        todo!("rule 1: {parts:?} {:?}", store.customer("token"))
    }
}

/// Like `Json`, but its errors have our form.
pub struct Input<T>(pub T);

impl<S: Send + Sync, T: DeserializeOwned> FromRequest<S> for Input<T> {
    type Rejection = ApiError;
    async fn from_request(request: Request, state: &S) -> Result<Self, ApiError> {
        let _ = (request, state);
        todo!("rule 2: ask Json, and turn its error into BadInput")
    }
}

/// The kitchen wants to know about each new reservation.
async fn tell_the_kitchen(_reservation: &Reservation) {
    tokio::task::yield_now().await;
}

async fn create(
    me: Customer,
    State(store): State<Store>,
    Input(wish): Input<Wish>,
) -> Result<(StatusCode, Json<Reservation>), ApiError> {
    todo!(
        "rules 2, 3 and 6: {me:?} {wish:?} {:?}",
        tell_the_kitchen(&store.reserve(me, &wish)?).await
    )
}

async fn show(
    me: Customer,
    State(store): State<Store>,
    Path(id): Path<u32>,
) -> Result<Json<Reservation>, ApiError> {
    store.show(me, id).map(Json)
}

async fn cancel(
    me: Customer,
    State(store): State<Store>,
    Path(id): Path<u32>,
) -> Result<StatusCode, ApiError> {
    store.cancel(me, id)?;
    Ok(StatusCode::NO_CONTENT)
}

pub fn app(store: Store) -> Router {
    Router::new()
        .route("/reservations", post(create))
        .route("/reservations/{id}", get(show).delete(cancel))
        .route("/live", get(|| async { "ok" }))
        .with_state(store)
}
