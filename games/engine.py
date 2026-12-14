"""Shared rules and command parsing for the terminal games."""

from random import Random


class Game:
    title: str
    teaser: str
    goal: str
    commands: str
    limit: int

    def __init__(self, rng: Random):
        self.rng = rng
        self.turn = 0
        self.won = False

    def view(self) -> str:
        raise NotImplementedError

    def act(self, words: list[str]) -> str | None:
        """Apply a move. Return None for invalid commands, without changing state."""
        raise NotImplementedError


def position(label: str, width: int, height: int) -> tuple[int, int] | None:
    if len(label) != 2 or not ('a' <= label[0] < chr(ord('a') + width)):
        return None
    if not ('1' <= label[1] <= str(height)):
        return None
    return ord(label[0]) - ord('a'), int(label[1]) - 1


def coordinate(point: tuple[int, int]) -> str:
    x, y = point
    return f'{chr(ord("A") + x)}{y + 1}'


def grid(rows: list[list[str]]) -> str:
    columns = ' '.join(chr(ord('A') + x) for x in range(len(rows[0])))
    return '\n'.join([f'  {columns}', *(f'{y} {" ".join(row)}' for y, row in enumerate(rows, 1))])
