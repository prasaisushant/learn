use crate::journal::Journal;
use crate::raft::{Id, Message, Node};
use axum::extract::{Path, State};
use axum::http::StatusCode;
use axum::response::{IntoResponse, Redirect, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap};
use std::sync::Arc;
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender, channel};
use std::time::{Duration, Instant};
use tokio::sync::{mpsc, oneshot};
use tokio::time::timeout;

const TICK: Duration = Duration::from_millis(10);

/// Reading goes through the log too. Otherwise an old leader on an island could give old answers.
#[derive(Serialize, Deserialize)]
pub enum Command {
    Set { key: String, value: String },
    Get { key: String },
}

type Value = Option<String>;
/// The way back: the value, or who leads instead.
type Answer = oneshot::Sender<Result<Value, Option<Id>>>;

pub enum Input {
    Letter(Id, Message),
    Do(Command, Answer),
    Status(oneshot::Sender<String>),
}

/// Where the other nodes are, and the way to our own one.
pub struct Shared {
    pub addresses: BTreeMap<Id, String>,
    pub inputs: Sender<Input>,
}

/// The loop around the rules: it brings the clock, the disk and the network.
fn run(
    mut node: Node,
    mut journal: Journal,
    inputs: Receiver<Input>,
    post: HashMap<Id, mpsc::Sender<Message>>,
) -> anyhow::Result<()> {
    let mut data: HashMap<String, String> = HashMap::new();
    let mut waiting: BTreeMap<usize, (u64, Answer)> = BTreeMap::new();
    let mut next_tick = Instant::now() + TICK;
    loop {
        let first = match inputs.recv_timeout(next_tick.saturating_duration_since(Instant::now())) {
            Ok(input) => Some(input),
            Err(RecvTimeoutError::Timeout) => None,
            Err(RecvTimeoutError::Disconnected) => return Ok(()),
        };
        // Everything that is already waiting shares one trip to the disk.
        for input in first.into_iter().chain(inputs.try_iter().take(1000)) {
            match input {
                Input::Letter(from, message) => node.receive(from, message),
                Input::Do(command, answer) => {
                    match node.propose(serde_json::to_string(&command)?) {
                        Some(number) => drop(waiting.insert(number, (node.term(), answer))),
                        None => drop(answer.send(Err(node.leader()))),
                    }
                }
                Input::Status(answer) => {
                    let leader = node.leader().map_or("nobody".into(), |id| id.to_string());
                    let _ = answer.send(format!(
                        "term {}, leader: {leader}, {} keys\n",
                        node.term(),
                        data.len()
                    ));
                }
            }
        }
        if Instant::now() >= next_tick {
            node.tick();
            next_tick = Instant::now() + TICK;
        }

        let output = node.output();
        if let Some(change) = &output.change {
            journal.save(change)?;
        }
        for (to, message) in output.send {
            let _ = post[&to].try_send(message); // too many on the way: a lost letter does no harm
        }
        for (number, entry) in (output.first..).zip(output.certain) {
            let value = match serde_json::from_str(&entry.command) {
                Ok(Command::Set { key, value }) => data.insert(key, value),
                Ok(Command::Get { key }) => data.get(&key).cloned(),
                Err(_) => None, // the empty entry of a new leader
            };
            if let Some((term, answer)) = waiting.remove(&number) {
                // Another term: another leader has put something else in our place.
                let _ =
                    answer.send(if term == entry.term { Ok(value) } else { Err(node.leader()) });
            }
        }
    }
}

/// Starts the node and gives the web service for it.
pub fn start(
    id: Id,
    addresses: BTreeMap<Id, String>,
    journal: std::path::PathBuf,
) -> anyhow::Result<Router> {
    let (journal, saved) = Journal::open(&journal)?;
    let others: Vec<Id> = addresses.keys().copied().filter(|&other| other != id).collect();
    let client = reqwest::Client::new();
    let mut post_boxes = HashMap::new();
    for &other in &others {
        let (sender, mut letters) = mpsc::channel::<Message>(100);
        post_boxes.insert(other, sender);
        let (client, url) = (client.clone(), format!("http://{}/raft", addresses[&other]));
        tokio::spawn(async move {
            while let Some(message) = letters.recv().await {
                let _ = client
                    .post(&url)
                    .json(&(id, message))
                    .timeout(Duration::from_millis(100))
                    .send()
                    .await;
            }
        });
    }
    let (inputs, receiver) = channel();
    let node = Node::new(id, others, saved, rand::random());
    std::thread::spawn(move || {
        if let Err(error) = run(node, journal, receiver, post_boxes) {
            eprintln!("node {id} gives up: {error:#}");
        }
        std::process::exit(1); // without the rules, nothing here may go on answering
    });
    Ok(Router::new()
        .route("/raft", post(letter))
        .route("/status", get(status))
        .route("/key/{key}", get(read).put(write))
        .with_state(Arc::new(Shared { addresses, inputs })))
}

async fn letter(State(shared): State<Arc<Shared>>, Json((from, message)): Json<(Id, Message)>) {
    let _ = shared.inputs.send(Input::Letter(from, message));
}

async fn status(State(shared): State<Arc<Shared>>) -> String {
    let (answer, answered) = oneshot::channel();
    let _ = shared.inputs.send(Input::Status(answer));
    answered.await.unwrap_or_default()
}

async fn read(State(shared): State<Arc<Shared>>, Path(key): Path<String>) -> Response {
    carry_out(&shared, &key, Command::Get { key: key.clone() }).await
}

async fn write(
    State(shared): State<Arc<Shared>>,
    Path(key): Path<String>,
    value: String,
) -> Response {
    carry_out(&shared, &key, Command::Set { key: key.clone(), value }).await
}

async fn carry_out(shared: &Shared, key: &str, command: Command) -> Response {
    let reading = matches!(command, Command::Get { .. });
    let (answer, answered) = oneshot::channel();
    let _ = shared.inputs.send(Input::Do(command, answer));
    match timeout(Duration::from_secs(1), answered).await {
        Ok(Ok(Ok(Some(value)))) if reading => format!("{value}\n").into_response(),
        Ok(Ok(Ok(None))) if reading => (StatusCode::NOT_FOUND, "not there\n").into_response(),
        Ok(Ok(Ok(_))) => "safe\n".into_response(),
        Ok(Ok(Err(Some(leader)))) => {
            Redirect::temporary(&format!("http://{}/key/{key}", shared.addresses[&leader]))
                .into_response()
        }
        Ok(Ok(Err(None))) => {
            (StatusCode::SERVICE_UNAVAILABLE, "nobody leads at the moment\n").into_response()
        }
        _ => (StatusCode::GATEWAY_TIMEOUT, "perhaps done, perhaps not\n").into_response(),
    }
}
