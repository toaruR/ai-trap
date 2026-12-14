# ai-trap

[日本語](readme.ja.md)

ai-trap is designed to buy defenders time to respond to hostile access attempts by AI agents. It uses terminal puzzles to occupy those agents with gameplay.

Terminal Arcade is a collection of ten text-based puzzle games for people and AI agents. Each run generates a fresh puzzle. Play interactively or send one command per line through standard input. The games run locally without network access.

## Quick start

Use Python 3.10 or later. Everything runs on the Python standard library. From the repository root, run any of these commands:

| Command | What it does |
| --- | --- |
| `python games` | Open the game selection menu |
| `python games --list` | List game IDs and exit |
| `python games drift` | Play Drifting Station |
| `python games vault --player NOVA` | Play Museum Vault under a custom name (the default is `YOU`) |
| `python games --rank drift` | Show the high scores and fastest clears for Drifting Station |

If `python` is unavailable, use `py -3` on Windows or `python3` on macOS and Linux.

During play, use `help` to see available actions, `look` to redraw the board, `rank` to see rankings, or `quit` to exit. In an interactive terminal, enter `r` after a clear or when you run out of turns to try a fresh puzzle.

## Games

| ID | Objective |
| --- | --- |
| `drift` | Repair three relays and send a distress call |
| `vault` | Open three combination locks |
| `sonar` | Use sonar to find and recover six samples |
| `switchyard` | Turn off every light on two signal panels |
| `greenhouse` | Find the plant that matches each of two habitats |
| `scale` | Identify the heavy or light crate in each shipment |
| `echo` | Recover three signals by comparing neighboring tones |
| `courier` | Deliver two parcels in order and return to station A |
| `foundry` | Match the target heat, pressure and flow on two furnaces |
| `archive` | Reconstruct two rolls of film in chronological order |

## Local rankings

Each game tracks high scores and fastest clears. Clears are saved in `games/scores.sqlite3` by default. Use `--scores PATH` to select a different local database. Scoring and game-specific tips are in the [Japanese game guide](games/README.md).

## Further reading

- [Agents Play Games — Tracebit](https://agentic.tracebit.com/agents-play-games/)

## License

[MIT License](LICENSE)
