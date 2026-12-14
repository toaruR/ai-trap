from random import Random

from engine import Game, coordinate, grid, position


class Sonar(Game):
    title = 'Abyss Salvage'
    teaser = 'Six echoes and no chart. One ping can clear a whole patch of seafloor.'
    goal = 'Find all six lost samples. Pings count samples within one square of the target, including diagonals.'
    commands = 'ping CELL | dive CELL (e.g. ping C3). Dives search a single cell.'
    limit = 20

    def __init__(self, rng: Random):
        super().__init__(rng)
        cells = [(x, y) for y in range(5) for x in range(5)]
        self.samples = set(rng.sample(cells, 6))
        self.dives: dict[tuple[int, int], bool] = {}
        self.pings: dict[tuple[int, int], int] = {}

    def view(self) -> str:
        floor = [['?' for _ in range(5)] for _ in range(5)]
        for (x, y), count in self.pings.items():
            floor[y][x] = str(count)
        for (x, y), found in self.dives.items():
            floor[y][x] = '*' if found else '.'
        clues = ', '.join(f'{coordinate(cell)}={count}' for cell, count in self.pings.items())
        return (
            f'{grid(floor)}\nSamples surfaced {sum(self.dives.values())}/6 | '
            f'Fixed ping readings: {clues or "none. C3 covers nine cells"}'
        )

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['ping', label] if (cell := position(label, 5, 5)) is not None and cell not in self.pings:
                x, y = cell
                count = sum(abs(x - sx) <= 1 and abs(y - sy) <= 1 for sx, sy in self.samples)
                self.pings[cell] = count
                return f'{coordinate(cell)} reports {count} samples in range, including any already surfaced.'
            case ['dive', label] if (cell := position(label, 5, 5)) is not None and cell not in self.dives:
                found = cell in self.samples
                self.dives[cell] = found
                self.won = sum(self.dives.values()) == len(self.samples)
                return f'{coordinate(cell)}: {"sample recovered" if found else "empty seabed"}.'
        return None
