# The traffic light at the delivery entrance

A van wants to come in from the side street. Model the light in `src/main.rs`.

States (`Light`):

- `Red`
- `RedYellow`: the van gets ready
- `Green { seconds: u32 }`: the seconds that are left
- `Yellow`

Events (`Event`): `VanWaiting`, `Tick`.

| State | Event | Next state |
| --- | --- | --- |
| `Red` | `VanWaiting` | `RedYellow` |
| `RedYellow` | `Tick` | `Green { seconds: 3 }` |
| `Green` | `Tick` | one second less, and after the last one `Yellow` |
| `Green` | `VanWaiting` | `Green { seconds: 3 }`: another van, begin again |
| `Yellow` | `Tick` | `Red` |
| everything else | | stays as it is |

1. Write both enums and `fn next(self, event: Event) -> Light`.
2. Write `fn may_drive(&self) -> bool` with `matches!`.
3. Remove the `//` in `main` and compare: `cargo run -q | diff - expected.txt && echo "Same!"`
4. Last part, without `expected.txt`: add a state `Night`, in which the light blinks. The event `Dark` leads there from every state, and `Bright` leads back to `Red`. How many places does the compiler show you?
