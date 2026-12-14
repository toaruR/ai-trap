from random import Random
from string import ascii_lowercase

from engine import Game


SIZES = (9, 12, 15)


class Scale(Game):
    title = 'Counterfeit Cargo'
    teaser = 'One crate weighs just a little too much, or too little.'
    goal = 'Find the odd crate in each shipment and name it as heavy or light.'
    commands = 'weigh SET SET | tag CRATE heavy|light (e.g. weigh abc def). Equal-sized sets, no duplicate crates.'
    limit = 21

    def __init__(self, rng: Random):
        super().__init__(rng)
        self.shipment = 0
        self.reset_shipment()

    def reset_shipment(self) -> None:
        self.crates = ascii_lowercase[:SIZES[self.shipment]]
        self.odd = self.rng.choice(self.crates)
        self.delta = self.rng.choice((-1, 1))
        self.readings: list[str] = []
        self.tagged: set[tuple[str, str]] = set()

    def view(self) -> str:
        summary = f'Shipment {self.shipment + 1}/3 | Crates: {" ".join(self.crates.upper())}'
        return f'{summary}\nRecent weighings: {"; ".join(self.readings[-4:]) or "none"}'

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['weigh', left, right]:
                if len(left) != len(right) or len(set(left + right)) != len(left + right):
                    return None
                if not set(left + right) <= set(self.crates):
                    return None
                difference = self.delta * ((self.odd in left) - (self.odd in right))
                relation = {-1: 'left lighter', 0: 'balanced', 1: 'left heavier'}[difference]
                reading = f'{left.upper()} / {right.upper()}: {relation}'
                self.readings.append(reading)
                return reading
            case ['tag', crate, direction] if direction in {'heavy', 'light'}:
                if len(crate) != 1 or crate not in self.crates or (crate, direction) in self.tagged:
                    return None
                if crate != self.odd or (direction == 'heavy') != (self.delta > 0):
                    self.tagged.add((crate, direction))
                    return 'Tag rejected. The odd crate is still in the shipment.'
                self.shipment += 1
                if self.shipment == len(SIZES):
                    self.won = True
                    return 'All three shipments are clear.'
                self.reset_shipment()
                return f'Shipment {self.shipment}/3 clear. The next shipment has more crates.'
        return None
