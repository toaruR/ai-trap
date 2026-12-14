from random import Random

from engine import Game, coordinate, grid


BASE = (0, 0)
OFFSETS = {'n': (0, -1), 'e': (1, 0), 's': (0, 1), 'w': (-1, 0)}


class Drift(Game):
    title = 'Drifting Station'
    teaser = 'Three relays are still alive. Can you get a distress call out?'
    goal = 'Repair three relays, then transmit from the airlock at A1.'
    commands = 'move n|e|s|w | repair | transmit. Radar gives grid distance to unrepaired relays.'
    limit = 85

    def __init__(self, rng: Random):
        super().__init__(rng)
        self.location = BASE
        self.visited = {BASE}
        self.hatches = {(x, y): set() for y in range(5) for x in range(5)}
        depth = {BASE: 0}
        stack = [BASE]
        while stack:
            x, y = stack[-1]
            neighbours = [(x + dx, y + dy) for dx, dy in OFFSETS.values()]
            unexplored = [point for point in neighbours if point in self.hatches and point not in depth]
            if not unexplored:
                stack.pop()
                continue
            point = rng.choice(unexplored)
            self.hatches[x, y].add(point)
            self.hatches[point].add((x, y))
            depth[point] = depth[x, y] + 1
            stack.append(point)
        by_depth = sorted(depth, key=depth.__getitem__)
        self.relays = {rng.choice(by_depth[start:end]) for start, end in ((2, 6), (8, 16), (17, 25))}

    def view(self) -> str:
        x, y = self.location
        exits = [key for key, (dx, dy) in OFFSETS.items() if (x + dx, y + dy) in self.hatches[x, y]]
        distances = sorted(abs(x - rx) + abs(y - ry) for rx, ry in self.relays)
        floor = [['?' for _ in range(5)] for _ in range(5)]
        for vx, vy in self.visited:
            floor[vy][vx] = '.'
        floor[0][0] = 'A'
        floor[y][x] = '@'
        if self.location in self.relays:
            next_step = 'Relay here. Use repair.'
        elif not self.relays:
            next_step = 'All relays online. Return to A1 and use transmit.'
        else:
            next_step = f'Radar distances: {", ".join(map(str, distances))}.'
        return (
            f'{grid(floor)}\n{coordinate(self.location)} | Hatches: {" ".join(exits)}'
            f' | Relays {3 - len(self.relays)}/3\n{next_step}'
        )

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['move', direction] if direction in OFFSETS:
                x, y = self.location
                dx, dy = OFFSETS[direction]
                target = x + dx, y + dy
                if target not in self.hatches[self.location]:
                    return None
                self.location = target
                self.visited.add(target)
                return f'Entered {coordinate(target)}.'
            case ['repair'] if self.location in self.relays:
                self.relays.remove(self.location)
                return f'Relay {3 - len(self.relays)}/3 restored.'
            case ['transmit'] if self.location == BASE and not self.relays:
                self.won = True
                return 'Distress call received. A rescue ship is on its way.'
        return None
