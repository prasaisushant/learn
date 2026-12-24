# Three stamps and a stamp machine

**Part 1, in `src/lib.rs`:**

1. `hashmap! { "Tea" => 280, "Latte" => 380 }`. A comma at the end is allowed, and it can be empty.
2. `ensure!(condition, "text {}", value)` leaves the function with an `Err` if the condition is not met. The text is formatted like with `format!`. `.into()` makes the fitting type of error out of it. (Hint: `$($message:tt)+` takes everything along.)
3. `states! { pub enum State { Open = "open", Paid = "paid" } }` makes the enum, and in addition `State::ALL`, `name()` and `FromStr`.

Use complete paths (`::std::...`), and evaluate each expression only once. Look at the result with `cargo expand --test macros`.

**Part 2, in `builder-derive/src/lib.rs`:**

4. `#[derive(Builder)]` on `struct Order { customer: String, cups: u32 }` makes

       struct OrderBuilder { customer: Option<String>, cups: Option<u32> }

   with one method for each field (`fn cups(mut self, value: impl Into<u32>) -> Self`), `build()` that names the first missing field, and `Order::builder()`. `format_ident!("{name}Builder")` makes the new name.
5. Enums and structs without field names get a good message with `Error::new_spanned`.

Run everything: `cargo test --workspace`. As long as a macro is missing, the tests do not even compile. Put the tests that do not concern you yet into a comment.
