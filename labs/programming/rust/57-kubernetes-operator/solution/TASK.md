# The steward

Four functions are empty.

In `src/wanted.rs`:

- `deployment(cafe)`: a Deployment with `head(cafe)` as its metadata. `replicas` is `tills`, or 0 if the café is closed. The selector and the labels of the pods: `cafe` = name of the café. One container `till` with the image from the slip and port 80. Write it as `json!` like in `service`.
- `status(cafe, seen)`: `ready` is the number of ready copies in the Deployment (0 if it says nothing), `observed_generation` is the `generation` of the café.

In `src/control.rs`:

- `make_true(client, cafe)`: apply the Deployment and the Service (`apply(..)`). Then write the status with `patch_status`, but **only if it is different** from the one in `cafe.status`. Come again after 300 seconds.
- `say_goodbye(client, cafe)`: apply the farewell. Then there is nothing more to be done (`Action::await_change()`).

Test: `cargo test`. The first build takes a while, `k8s-openapi` is large.

If you have a cluster (`kind create cluster`): `cargo run -- crd | kubectl apply -f -`, then `cargo run`, and in a second window `kubectl apply -f airport.yaml`.
