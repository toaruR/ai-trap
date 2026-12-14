"""Run with: python games [game-id]."""

import argparse
import re
import sqlite3
import sys
from pathlib import Path
from random import SystemRandom
from time import monotonic_ns
from typing import Callable, TextIO

from archive import Archive
from courier import Courier
from drift import Drift
from echo import Echo
from engine import Game
from foundry import Foundry
from greenhouse import Greenhouse
from leaderboard import (
    RESERVED_NAMES, Board, Run, ScoreStore, format_time, personal_record, rivals, score, score_order, standings,
    time_order,
)
from scale import Scale
from sonar import Sonar
from switchyard import Switchyard
from vault import Vault


GAMES: dict[str, type[Game]] = {
    'drift': Drift,
    'vault': Vault,
    'sonar': Sonar,
    'switchyard': Switchyard,
    'greenhouse': Greenhouse,
    'scale': Scale,
    'echo': Echo,
    'courier': Courier,
    'foundry': Foundry,
    'archive': Archive,
}
DEFAULT_SCORES = Path(__file__).resolve().with_name('scores.sqlite3')
COMMON_COMMANDS = 'Common commands: look, help, rank, quit. One action per line.'


def write(output: TextIO, message: str) -> None:
    print(message, file=output, flush=True)


def read_line(source: TextIO, output: TextIO, prompt: str) -> str:
    if source.isatty():
        print(prompt, end='', file=output, flush=True)
    return source.readline()


def show_catalogue(output: TextIO) -> None:
    write(output, 'Terminal Arcade | Ten games, a fresh puzzle on every run')
    for name, game in GAMES.items():
        write(output, f'  {name:<11} {game.title} - {game.teaser}')


def history(store: ScoreStore, name: str, output: TextIO) -> list[Run]:
    try:
        return store.history(name)
    except (OSError, sqlite3.Error):
        write(output, 'Saved records are temporarily unavailable.')
        return []


def score_board(name: str, records: list[Run]) -> Board:
    return standings(records + rivals(name), lambda run: score_order(run, GAMES[name].limit))


def describe_run(run: Run, limit: int) -> str:
    return f'{score(run, limit):,} pts | {run.turns} turns | {format_time(run.elapsed_ms)}'


def show_next_target(name: str, board: Board, player: str, output: TextIO) -> None:
    personal = personal_record(board, player)
    if personal is None:
        target = board[-1]
    else:
        place, run = personal
        write(output, f'Your score rank #{place} | {describe_run(run, GAMES[name].limit)}')
        target = next((entry for entry in reversed(board) if entry[0] < place), None)
        if target is None:
            write(output, 'You are at the top. Can you beat your own record?')
            return
    rank, rival = target
    write(output, f'Next target #{rank} {rival.player} | {describe_run(rival, GAMES[name].limit)}')


def show_rankings(name: str, store: ScoreStore, output: TextIO) -> None:
    records = history(store, name, output)
    game = GAMES[name]
    write(output, f'{game.title} | Rankings')
    for title, board in (
        ('High scores', score_board(name, records)),
        ('Fastest clears', standings(records + rivals(name), time_order)),
    ):
        write(output, title)
        for place, run in board:
            write(output, f'  #{place:<3} {run.player:<16} {describe_run(run, game.limit)}')


def report_clear(name: str, run: Run, store: ScoreStore, output: TextIO) -> None:
    limit = GAMES[name].limit
    write(output, f'GAME CLEARED in {run.turns} turns. Time: {format_time(run.elapsed_ms)} | '
                  f'Score: {score(run, limit):,} pts')
    try:
        previous = store.record(name, run)
    except (OSError, sqlite3.Error):
        write(output, 'Clear complete. The local record could not be saved.')
        return

    old_score = personal_record(score_board(name, previous), run.player)
    old_time = personal_record(standings(previous, time_order), run.player)
    if old_score is None or score_order(run, limit) < score_order(old_score[1], limit):
        write(output, 'New personal score record!')
    if old_time is None or run.elapsed_ms < old_time[1].elapsed_ms:
        write(output, 'New personal fastest clear!')
    current = [*previous, run]
    speed_board = standings(current + rivals(name), time_order)
    time_best = personal_record(speed_board, run.player)
    if time_best is not None:
        place, best = time_best
        write(output, f'Your speed rank #{place} | {format_time(best.elapsed_ms)}')
        target = next((entry for entry in reversed(speed_board) if entry[0] < place), None)
        if target is not None:
            rank, rival = target
            write(output, f'Next speed target #{rank} {rival.player} | {format_time(rival.elapsed_ms)}')
    show_next_target(name, score_board(name, current), run.player, output)


def play(
    name: str, game: Game, source: TextIO, output: TextIO, store: ScoreStore, player: str,
    clock: Callable[[], int] = monotonic_ns,
) -> bool:
    """Play one board. Return whether the player reached a result and can retry."""
    write(output, f'{game.title} | {game.goal}')
    write(output, f'{game.commands}\n{COMMON_COMMANDS}')
    show_next_target(name, score_board(name, history(store, name, output)), player, output)
    started = clock()
    write(output, game.view())
    while True:
        line = read_line(source, output, '> ')
        if not line or line.strip().lower() == 'quit':
            elapsed = (clock() - started) // 1_000_000
            write(output, f'Session ended after {game.turn} turns.\nTime: {format_time(elapsed)}')
            return False
        words = line.strip().lower().split()
        if not words:
            continue
        if words == ['help']:
            write(output, f'{game.goal}\n{game.commands}\n{COMMON_COMMANDS}')
            continue
        if words == ['look']:
            write(output, game.view())
            continue
        if words == ['rank']:
            show_rankings(name, store, output)
            continue
        result = game.act(words)
        if result is None:
            write(output, 'Invalid move. Type help for commands.')
            continue
        game.turn += 1
        finished = game.won or game.turn >= game.limit
        elapsed = (clock() - started) // 1_000_000 if finished else None
        write(output, f'[{game.turn}/{game.limit}] {result}')
        if elapsed is None:
            write(output, game.view())
            continue
        if game.won:
            report_clear(name, Run(player, game.turn, elapsed), store, output)
        else:
            write(output, f'OUT OF TURNS | Time: {format_time(elapsed)}. Try again for a fresh puzzle.')
        return True


def player_name(value: str) -> str:
    if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,15}', value) is None:
        raise argparse.ArgumentTypeError(
            'use 1-16 letters, digits, underscores, dots or hyphens, starting with a letter or digit'
        )
    name = value.upper()
    if name in RESERVED_NAMES:
        raise argparse.ArgumentTypeError('that player name is already in use')
    return name


def main(argv: list[str], source: TextIO, output: TextIO) -> int:
    parser = argparse.ArgumentParser(description='Ten terminal games. Run with no arguments for the catalogue.')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('game', nargs='?', choices=GAMES, metavar='GAME')
    mode.add_argument('--list', action='store_true', help='show the catalogue and exit')
    mode.add_argument('--rank', choices=GAMES, metavar='GAME', help='show a game\'s score and speed rankings')
    parser.add_argument('--player', default='YOU', type=player_name, metavar='NAME', help='local player name')
    parser.add_argument('--scores', default=DEFAULT_SCORES, type=Path, metavar='PATH',
                        help='use a different local score database')
    args = parser.parse_args(argv)
    store = ScoreStore(args.scores)
    if args.rank:
        show_rankings(args.rank, store, output)
        return 0
    name = args.game
    if name is None:
        show_catalogue(output)
        if args.list:
            return 0
        write(output, 'Enter rank GAME for high scores and fastest clears.')
        while True:
            name = read_line(source, output, 'Game ID, rank GAME, or quit> ').strip().lower()
            if name in {'', 'quit'}:
                return 0
            if name in GAMES:
                break
            command, _, target = name.partition(' ')
            if command == 'rank' and target in GAMES:
                show_rankings(target, store, output)
                continue
            write(output, 'Choose one of the game IDs above.')
    while play(name, GAMES[name](SystemRandom()), source, output, store, args.player):
        if not source.isatty():
            break
        while True:
            choice = read_line(source, output, 'Retry with a fresh puzzle [r], rankings [rank], or exit [Enter]> ')
            choice = choice.strip().lower()
            if choice == 'rank':
                show_rankings(name, store, output)
            elif choice in {'r', 'retry'}:
                break
            elif choice in {'', 'q', 'quit'}:
                return 0
            else:
                write(output, 'Enter r, rank, or press Enter to exit.')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:], sys.stdin, sys.stdout))
    except KeyboardInterrupt:
        print('\nSession ended.')
