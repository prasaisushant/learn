# What must be changed?

`want.txt` lists the servers that should exist, `have.txt` those that do exist. Each line holds a name and a version.

Print a plan like this:

```text
create cache 7.2
change shop 1.8 -> 1.9
delete old-db 9.6
2 create, 2 change, 2 delete, 2 unchanged
```

- First all `create`, then all `change`, then all `delete`, each sorted by name.
- The last line holds the numbers.
- The result must be the same at every start.

Check: `cargo run -q | diff - expected.txt && echo "Same!"`

Extra: print `create 2: cache, web-3` in one line per kind.
