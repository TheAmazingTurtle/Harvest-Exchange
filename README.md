# Harvest Exchange
*CMSC 137 client–server networking mini-project*

A multi-client TCP application written with Python's `socket` and `threading`
modules. The server is authoritative: it owns all shared state, serves many
clients at once, and pushes updates to every connected client in real time.
The application running on top of the network layer is a multiplayer farming
game with one shared supply-and-demand market.

The project has two components:

| Component | Folder | Depends on | Role |
|---|---|---|---|
| **Networking modules** | `network/` | standard library only | TCP server and client, message framing, request validation, per-connection send locks, logging |
| **Game components** | `game/` | `network/`, `pygame-ce` (client only) | Game rules and shared state (`game/logic/`), pygame user interface (`game/ui/`) |

## Architecture

```
      CLIENT (one per player)                   SERVER (one process)
 ┌──────────────────────────────┐     ┌──────────────────────────────────────┐
 │ game/ui                      │     │ game/logic                           │
 │   App, screens, GameModel    │     │   GameState (one lock), Clock thread │
 │   pygame loop                │     │   PlayerSession per client           │
 ├──────────────────────────────┤     ├──────────────────────────────────────┤
 │ network/client.py            │     │ network/server.py, connection.py     │
 │   receiver thread -> queue   │     │   accept loop, thread per client,    │
 │                              │     │   send lock per connection           │
 ├──────────────────────────────┤     ├──────────────────────────────────────┤
 │ network/framing.py           │     │ network/framing.py                   │
 │   one JSON object per line   │     │   one JSON object per line           │
 └──────────────┬───────────────┘     └──────────────────┬───────────────────┘
                │                                        │
                └────────── TCP, port 5050 ──────────────┘
```

The game layer on each side only exchanges messages (Python dicts) with the
network layer below it. Requests go up the server's stack to a `PlayerSession`;
replies go back the same way, and the `Clock` thread broadcasts `TICK`,
`PLOT_UPDATE` and `DAY_END` through each player's `Connection`.

The two entry points connect the components:

| File | Role |
|---|---|
| `Genilo_K_MP_server.py` | Creates `GameState`, starts the `Clock`, and runs `TcpServer` with one `PlayerSession` per client |
| `Genilo_K_MP_client.py` | Starts the pygame `App`, which talks to the server through `network.client.Network` |

## Project layout

### Networking modules (`network/`, standard library only)

| File | Class / function | Role |
|---|---|---|
| `config.py` | — | Addresses, port, `recv()` size, connect timeout, max line length |
| `framing.py` | `encode()`, `LineDecoder` | The wire format: one JSON object per `\n`-terminated line |
| `protocol.py` | `Request`, `Reject` | Type-checked access to message fields; a refused request becomes an `ERROR` |
| `connection.py` | `Connection` | Server side of one TCP connection: socket, send lock, message stream |
| `server.py` | `TcpServer` | Listening socket, one thread per client, `QUIT`/`ERROR` handling, calls a session |
| `client.py` | `Network` | Client side: connect with timeout, receiver thread, message queue |
| `log.py` | `log()` | Timestamped logging |

### Game components (`game/`)

| File | Class | Role |
|---|---|---|
| `config.py` | — | Every game value: clock, crops, prices, upgrades |
| `logic/game_state.py` | `GameState` | Owns the lock, clock tick, farms and market |
| `logic/session.py` | `PlayerSession` | One client's session: JOIN, then game requests |
| `logic/clock.py` | `Clock` | Thread that advances the game every tick and broadcasts the result |
| `logic/farm.py` | `Farm` | One player's coins, seeds, warehouse and plots |
| `logic/plot.py` | `Plot` | One plot: empty → growing → ready |
| `logic/market.py` | `Market` | Prices, supply and the end-of-day price update |
| `ui/app.py` | `App` | Window, main loop, routes server messages, switches screens |
| `ui/game_model.py` | `GameModel` | Read-only copy of the state the server sent |
| `ui/screen.py`, `ui/game_screen.py` | `Screen`, `GameScreen` | Base screens: drawing, input, buttons, top bar |
| `ui/join_screen.py` | `JoinScreen` | Start screen: New session or Reconnect, then a short form |
| `ui/farm_screen.py`, `ui/seed_carousel.py` | `FarmScreen`, `SeedCarousel` | Plot grid, inventory, plant/water/harvest |
| `ui/market_screen.py` | `MarketScreen` | Buy/sell, upgrade, price graph, leaderboard |
| `ui/painter.py`, `ui/button.py`, `ui/toasts.py`, `ui/icons.py` | `Painter`, `Button`, `Toasts`, `icon()` | Drawing helpers; pixel-art icons for the start screen |
| `ui/crop_sprites.py`, `ui/settings.py` | — | Sprite loading; window size, colors, font |
| `ui/clipboard.py` | — | Copy the farm code / paste into forms (`pygame.scrap`) |

Game rules, balance values, controls and art are described in
[`docs/GAME.md`](docs/GAME.md).

## Networking

### Transport

**TCP**. Every action changes shared state (coins, prices, plots),
so messages must arrive complete, once, and in order. TCP guarantees that;
over UDP the application would have to rebuild acknowledgements, retransmission
and ordering itself. The traffic is small and infrequent (one `TICK` per second
plus player actions), so TCP's overhead does not matter.

### Framing

TCP delivers a byte stream, not messages: one `recv()` can return half a
message, or several messages at once. Each message is therefore sent as one
JSON object followed by `\n`. `json.dumps` escapes newlines inside
strings, so `\n` can only mean "end of message".

`LineDecoder` (in `network/framing.py`) buffers received bytes and returns only
complete lines. If an unfinished line grows past `MAX_LINE` (4096 bytes), or a
line is not valid JSON, the server closes the connection. Without that limit, a
misbehaving client could make the buffer grow without end.

### Connection lifecycle

1. The client opens a TCP connection, with a 5 s timeout for the handshake.
2. The server accepts it and starts a thread for it, with a new `PlayerSession`.
3. The client sends `JOIN`. Until it is accepted, any other request gets an `ERROR`.
4. The server replies `WELCOME` with the complete game state. From then on
   the client sends requests and receives replies and broadcasts.
5. The client leaves with `QUIT`, or the connection drops (empty `recv()` or
   socket error). The server treats both the same: the session closes, the
   farm goes offline, and it is kept for 5 minutes.
6. Reconnecting with the farm code within those 5 minutes restores the farm.
   A code that is already online is refused with `ERROR`.

A refused request (bad field, not enough coins, ...) gets an `ERROR` reply,
and the connection stays open. Only protocol errors (invalid JSON, oversized
line) close it.

### Protocol

Every message has a `"type"` field. `QUIT` and `ERROR` are handled by the
network layer (`network/protocol.py`, `network/server.py`); all other types
belong to the game.

| Message | Direction | Fields |
|---|---|---|
| `JOIN` | C → S | `name`, `code` (optional) |
| `WELCOME` | S → C | `code`, `name`, `grid`, `plots[]`, `coins`, `seeds`, `crops`, `day`, `weekday`, `tick`, `day_tick`, `day_ticks`, `prices`, `price_history`, `crops_info`, `upgrades`, `water_cooldown`, `players_online`, `leaderboard` |
| `PLANT` | C → S | `x`, `y`, `seed` |
| `WATER` | C → S | `x`, `y` |
| `HARVEST` | C → S | `x`, `y` |
| `PLOT_UPDATE` | S → C | `x`, `y`, `crop`, `state`, `growth` (ticks left), `ready_at`, `water_ready_at` |
| `BUY` | C → S | `item` (crop name or `"upgrade"`), `qty` |
| `SELL` | C → S | `crop`, `qty` |
| `INVENTORY` | S → C | `coins`, `seeds`, `crops`, `grid` |
| `TICK` | S → all | `tick`, `day_tick` |
| `DAY_END` | S → all | `day`, `weekday`, `prices`, `players_online`, `market` (demand/supply per crop), `leaderboard` |
| `ERROR` | S → C | `reason` |
| `QUIT` | C → S | — |

Example exchange:

```
C → S  {"type":"JOIN","name":"Ana","code":null}
S → C  {"type":"WELCOME","code":"RBWFDA","coins":100,"grid":2,...}
C → S  {"type":"BUY","item":"leek","qty":2}
S → C  {"type":"INVENTORY","coins":64,"seeds":{"leek":2,...},...}
S → C  {"type":"TICK","tick":61,"day_tick":1}
C → S  {"type":"PLANT","x":5,"y":0,"seed":"leek"}
S → C  {"type":"ERROR","reason":"bad x"}
```

### Concurrency

- **Server.** One thread per client (started by `TcpServer`) and one clock thread
  (`Clock`). All game state sits behind a single `threading.Lock`, owned by
  `GameState`. Each `Connection` also has its own send lock, so the clock thread and
  the client's own thread never interleave bytes on the same socket.
  Replies are built while the game lock is held and sent after it is released, so a
  slow client cannot stall the game.
- **Client.** A receiver thread (`network/client.py`) reads the socket, splits it into
  lines and puts decoded messages into a `queue.Queue`. The pygame loop empties that
  queue every frame, so the window never blocks on `recv()`. Messages from an older,
  already closed socket are discarded.

### Network settings

| Setting | Value | Where |
|---|---|---|
| Transport | TCP | `network/server.py` |
| Server listen address / port | `0.0.0.0` / `5050` | `network/config.py`, `--host` / `--port` |
| Client default server | `127.0.0.1:5050` | `network/config.py`, command line, start screen |
| Framing | One JSON object per line, `\n`-terminated | `network/framing.py` |
| Max line length | 4096 bytes. Longer lines or invalid JSON close the connection | `network/config.py` |
| `recv()` size | 4096 bytes | `network/config.py` |
| Client connect timeout | 5 s | `network/config.py` |
| Socket option | `SO_REUSEADDR`, so the server can restart on the same port at once | `network/server.py` |

## Running

```bash
python3 -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt   # pygame-ce (plain pygame does not build on Python 3.15 yet)

python Genilo_K_MP_server.py                          # listens on 0.0.0.0:5050, 1 tick/s
python Genilo_K_MP_server.py --port 6000 --tick 0.1   # 10x speed, for testing

python Genilo_K_MP_client.py                          # connects to 127.0.0.1:5050
python Genilo_K_MP_client.py 192.168.1.20 5050        # another machine on the LAN
```

The server address can also be edited on the client's start screen. To play across machines, run the server on one computer, allow TCP port 5050 through its firewall, and connect the clients to its LAN address.

## Credits

Font and sprites: see [`CREDIT.md`](CREDIT.md).
