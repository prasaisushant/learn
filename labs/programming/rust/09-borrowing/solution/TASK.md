# Five conflicts

What each part should do:

1. Look at the first order, add one more order, print the first.
2. Make every price 10 cents higher.
3. Remove all orders with 0 cups.
4. Move all bags from shelf 1 to shelf 0.
5. Give back a finished label.

For each error, first write the story with its three places as a comment. Then repair it. At most one `clone`.

Check: `cargo run -q | diff - expected.txt && echo "Same!"`
