from itertools import product
from random import Random

from engine import Game


TRAITS = ('leaf', 'stem', 'root')
PROFILES = list(product(('round', 'sharp'), ('soft', 'rigid'), ('pale', 'dark')))
POTS = 'abcdefgh'


class Greenhouse(Game):
    title = 'Night Greenhouse'
    teaser = 'Eight look-alike plants, one survivor for each habitat.'
    goal = 'Find the plant matching all three traits in each of two habitats.'
    commands = 'probe POT leaf|stem|root | plant POT (e.g. probe a leaf). Pots A-H.'
    limit = 36

    def __init__(self, rng: Random):
        super().__init__(rng)
        self.habitat = 0
        self.reset_habitat()

    def reset_habitat(self) -> None:
        self.profiles = dict(zip(POTS, self.rng.sample(PROFILES, len(POTS))))
        self.target = self.rng.choice(PROFILES)
        self.notes: dict[str, dict[str, str]] = {pot: {} for pot in POTS}
        self.rejected: set[str] = set()

    def view(self) -> str:
        target = ', '.join(f'{name} {value}' for name, value in zip(TRAITS, self.target))
        table = ['POT  LEAF   STEM   ROOT']
        for pot, notes in self.notes.items():
            values = ' '.join(f'{notes.get(trait, "?"):<6}' for trait in TRAITS)
            status = ' eliminated' if pot in self.rejected else ''
            table.append(f'{pot.upper():<4} {values.rstrip()}{status}')
        return f'Habitat {self.habitat + 1}/2 | Required: {target}\n' + '\n'.join(table)

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['probe', pot, trait] if pot in self.profiles and trait in TRAITS and trait not in self.notes[pot]:
                value = self.profiles[pot][TRAITS.index(trait)]
                self.notes[pot][trait] = value
                return f'Pot {pot.upper()} has {trait} {value}.'
            case ['plant', pot] if pot in self.profiles and pot not in self.rejected:
                if self.profiles[pot] != self.target:
                    self.rejected.add(pot)
                    return f'Pot {pot.upper()} is incompatible.'
                self.habitat += 1
                if self.habitat == 2:
                    self.won = True
                    return 'Both habitats now have a viable plant.'
                self.reset_habitat()
                return 'Habitat 1/2 stable. A fresh tray is ready for habitat 2.'
        return None
