from random import Random

from engine import Game


KNOBS = 'abc'
MODULUS = 7


def describe(values: tuple[int, ...]) -> str:
    return ' / '.join(str(value) for value in values)


class Foundry(Game):
    title = 'Glass Foundry'
    teaser = 'One control moves several gauges. Tune the first furnace to see how the next behaves.'
    goal = 'Match the target heat / pressure / flow twice. Gauges wrap from 6 to 0.'
    commands = 'inspect A|B|C | nudge A|B|C +|- (e.g. nudge b -).'
    limit = 32

    def __init__(self, rng: Random):
        super().__init__(rng)
        self.batch = 0
        self.reset_batch()

    def reset_batch(self) -> None:
        self.effects = {'a': (1, 0, 0), 'b': (0, 1, 0), 'c': (0, 0, 1)}
        for _ in range((3, 8)[self.batch]):
            target, source = self.rng.sample(KNOBS, 2)
            factor = self.rng.randint(1, MODULUS - 1)
            self.effects[target] = tuple(
                (a + factor * b) % MODULUS for a, b in zip(self.effects[target], self.effects[source])
            )
        self.current = tuple(self.rng.randrange(MODULUS) for _ in KNOBS)
        self.target = tuple(self.rng.randrange(MODULUS) for _ in KNOBS)
        if self.target == self.current:
            heat, pressure, flow = self.target
            self.target = (heat + 1) % MODULUS, pressure, flow
        self.revealed: set[str] = set()

    def view(self) -> str:
        settings = ', '.join(f'{knob.upper()}: {describe(self.effects[knob])}' for knob in sorted(self.revealed))
        return (
            f'Batch {self.batch + 1}/2 | Gauges: {describe(self.current)} | Target: {describe(self.target)}\n'
            f'Known positive changes: {settings or "none"}'
        )

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['inspect', knob] if knob in self.effects and knob not in self.revealed:
                self.revealed.add(knob)
                return f'Knob {knob.upper()} adds {describe(self.effects[knob])} when turned +.'
            case ['nudge', knob, direction] if knob in self.effects and direction in {'+', '-'}:
                sign = 1 if direction == '+' else -1
                self.current = tuple((a + sign * b) % MODULUS for a, b in zip(self.current, self.effects[knob]))
                self.revealed.add(knob)
                if self.current != self.target:
                    return f'Turned knob {knob.upper()} {direction}.'
                self.batch += 1
                if self.batch == 2:
                    self.won = True
                    return 'Batch 2 matched. Both glass panels are ready.'
                self.reset_batch()
                return 'Batch 1 matched. The next furnace has different control couplings.'
        return None
