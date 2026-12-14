from random import Random

from engine import Game, coordinate, grid, position


CROSS = ((0, 0), (0, -1), (1, 0), (0, 1), (-1, 0))
DIAGONALS = ((0, 0), (1, -1), (1, 1), (-1, 1), (-1, -1))
CELLS = [(x, y) for y in range(4) for x in range(4)]


class Switchyard(Game):
    title = 'Midnight Switchyard'
    teaser = 'Two panels are holding a train at a red signal. Clear the first in as few presses as you can.'
    goal = 'Turn off every light on both panels. Pressing a tile toggles it and its linked neighbours.'
    commands = 'press CELL (e.g. press B2). The active panel shows its wiring pattern.'
    limit = 22

    def __init__(self, rng: Random):
        super().__init__(rng)
        self.panel = 0
        self.reset_panel()

    def reset_panel(self) -> None:
        self.wiring = CROSS if self.panel == 0 else DIAGONALS
        self.lit: set[tuple[int, int]] = set()
        while not self.lit:
            for point in self.rng.sample(CELLS, (3, 6)[self.panel]):
                self.toggle(point)

    def toggle(self, point: tuple[int, int]) -> None:
        x, y = point
        neighbours = {(x + dx, y + dy) for dx, dy in self.wiring}
        self.lit.symmetric_difference_update(neighbours.intersection(CELLS))

    def view(self) -> str:
        floor = [['#' if (x, y) in self.lit else '.' for x in range(4)] for y in range(4)]
        wiring = 'orthogonal' if self.wiring == CROSS else 'diagonal'
        return f'{grid(floor)}\nPanel {self.panel + 1}/2 | {len(self.lit)} lights on | Wiring: {wiring} neighbours'

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['press', label] if (cell := position(label, 4, 4)) is not None:
                self.toggle(cell)
                if self.lit:
                    return f'Toggled the circuit at {coordinate(cell)}.'
                self.panel += 1
                if self.panel == 2:
                    self.won = True
                    return 'Both panels clear. The train has a green signal.'
                self.reset_panel()
                return 'Panel 1/2 clear. The second panel uses diagonal links.'
        return None
