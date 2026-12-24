# Three partners, one type

Inside, there is only `Order`. It exists already, with its check in `Order::new`.

1. `from_web(json)`: one object from the website.

       {"customerName": "Null", "type": "Latte", "cupCount": 2, "price": 9.0}

   `cupCount` may be missing, then it is 1. `price` is in euros. 0 to 10,000 euros are allowed. The website adds new fields now and then: ignore them.

2. `from_app(lines)`: one event per line.

       {"event":"ordered","customer":"Ada","drink":"Tea","cups":1,"cents":280}
       {"event":"cancelled","customer":"Ada"}

   `cancelled` removes all orders of this customer so far. The app also sends other events that do not concern us. Skip them (hint: a variant with `#[serde(other)]`). A line that cannot be read is an error that begins with `line 2: `.

3. `from_hotel(table)`: a CSV table with the columns `Guest,Drink,Cups,Cents`. A bad row must not stop the others: give back the good orders and the messages about the bad ones.
