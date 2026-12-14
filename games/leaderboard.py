"""Local score history and built-in rivals."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


# Each tuple is (player, turns, elapsed milliseconds).
TARGETS = {
    'drift': (('LANTERN', 70, 148_532), ('MICA', 52, 87_231), ('RELAY6', 40, 48_052), ('NIGHTSHIFT', 30, 31_394)),
    'vault': (('INKFINCH', 24, 151_483), ('ROOK27', 18, 86_252), ('QUILL', 14, 46_350), ('NIGHTSHIFT', 11, 24_871)),
    'sonar': (('DUSK', 19, 117_384), ('LANTERN', 16, 72_883), ('KESTREL', 13, 41_297), ('BRINE', 11, 22_381)),
    'switchyard': (('ROOK27', 16, 113_201), ('DUSK', 12, 67_313), ('MICA', 9, 19_632), ('JUNCTION', 7, 26_419)),
    'greenhouse': (('LANTERN', 35, 145_184), ('HELIOTROPE', 24, 93_544), ('QUILL', 18, 54_129), ('FERN8', 14, 35_643)),
    'scale': (('FERN8', 19, 141_333), ('KESTREL', 16, 87_248), ('ROOK27', 13, 51_241), ('TARE', 12, 24_796)),
    'echo': (('CIRRUS', 23, 137_897), ('QUILL', 21, 86_157), ('RELAY6', 18, 48_082), ('BRINE', 18, 28_119)),
    'courier': (('INKFINCH', 45, 147_122), ('MICA', 30, 96_534), ('JUNCTION', 21, 47_363), ('PONYEXPRESS', 15, 26_840)),
    'foundry': (('TARE', 29, 142_246), ('CIRRUS', 23, 88_384), ('HELIOTROPE', 18, 50_847), ('CINDER4', 14, 24_433)),
    'archive': (('RELAY6', 31, 146_445), ('MICA', 26, 95_389), ('INKFINCH', 23, 26_468), ('QUILL', 20, 31_157)),
}
RESERVED_NAMES = {player for game in TARGETS.values() for player, _, _ in game}


@dataclass(frozen=True)
class Run:
    player: str
    turns: int
    elapsed_ms: int


Board = list[tuple[int, Run]]
Order = Callable[[Run], tuple[int, ...]]


def score(run: Run, limit: int) -> int:
    return 1000 + 25 * (limit - run.turns) + max(0, 120 - run.elapsed_ms // 1000)


def score_order(run: Run, limit: int) -> tuple[int, ...]:
    return -score(run, limit), run.elapsed_ms, run.turns


def time_order(run: Run) -> tuple[int, ...]:
    return run.elapsed_ms, run.turns


def format_time(elapsed_ms: int) -> str:
    seconds, milliseconds = divmod(elapsed_ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    return f'{minutes}:{seconds:02}.{milliseconds:03}'


def standings(runs: list[Run], order: Order) -> Board:
    """Rank one record per player, with shared places for equal records."""
    places: Board = []
    seen: set[str] = set()
    last_key = None
    rank = 0
    for run in sorted(runs, key=order):
        if run.player in seen:
            continue
        seen.add(run.player)
        key = order(run)
        if key != last_key:
            rank = len(places) + 1
            last_key = key
        places.append((rank, run))
    return places


def personal_record(board: Board, player: str) -> tuple[int, Run] | None:
    return next((entry for entry in board if entry[1].player == player), None)


def rivals(game: str) -> list[Run]:
    return [Run(name, turns, elapsed_ms) for name, turns, elapsed_ms in TARGETS[game]]


class ScoreStore:
    def __init__(self, path: Path):
        self.path = path

    def history(self, game: str) -> list[Run]:
        if not self.path.exists():
            return []
        # Open read-only so ranking and abandoned sessions never create a database.
        with closing(sqlite3.connect(self.path.resolve().as_uri() + '?mode=ro', uri=True)) as connection:
            return self._select(connection, game)

    def record(self, game: str, run: Run) -> list[Run]:
        """Save a clear and return the preceding history in the same write transaction."""
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute('''
                CREATE TABLE IF NOT EXISTS clears (
                    id INTEGER PRIMARY KEY,
                    game TEXT NOT NULL,
                    player TEXT NOT NULL,
                    turns INTEGER NOT NULL CHECK (turns > 0),
                    elapsed_ms INTEGER NOT NULL CHECK (elapsed_ms >= 0)
                )
            ''')
            connection.execute('CREATE INDEX IF NOT EXISTS clears_game ON clears(game)')
            inserted = connection.execute(
                'INSERT INTO clears (game, player, turns, elapsed_ms) VALUES (?, ?, ?, ?)',
                (game, run.player, run.turns, run.elapsed_ms),
            )
            return self._select(connection, game, excluding=inserted.lastrowid)

    @staticmethod
    def _select(connection: sqlite3.Connection, game: str, excluding: int | None = None) -> list[Run]:
        rows = connection.execute(
            'SELECT player, turns, elapsed_ms FROM clears WHERE game = ? AND id IS NOT ?',
            (game, excluding),
        )
        return [Run(player, turns, elapsed_ms) for player, turns, elapsed_ms in rows]
