from random import Random
from string import ascii_lowercase

from engine import Game


SIZES = (4, 5, 6)
TONES = '0123'


class Echo(Game):
    title = 'Echo Array'
    teaser = 'A broken antenna can hear changes in pitch. One tuner still reads an absolute tone.'
    goal = 'Recover three signals. Tones wrap 3 to 0. A step from 3 to 1 reads +2.'
    commands = 'tune ANCHOR | listen LEFT RIGHT (adjacent channels) | sync DIGITS (tones 0-3).'
    limit = 24

    def __init__(self, rng: Random):
        super().__init__(rng)
        self.band = 0
        self.reset_band()

    def reset_band(self) -> None:
        size = SIZES[self.band]
        self.channels = ascii_lowercase[:size]
        self.tones = [self.rng.randrange(4) for _ in range(size)]
        self.anchor = self.rng.choice(self.channels)
        self.anchor_reading: int | None = None
        self.steps: dict[tuple[str, str], int] = {}

    def view(self) -> str:
        anchor = self.anchor.upper()
        if self.anchor_reading is not None:
            anchor = f'{anchor}={self.anchor_reading}'
        differences = ', '.join(
            f'{first.upper()}->{last.upper()} +{step}' for (first, last), step in sorted(self.steps.items())
        )
        return (
            f'Band {self.band + 1}/3 | Channels: {" ".join(self.channels.upper())} | Tuner: {anchor}\n'
            f'Pitch steps: {differences or "none yet"}'
        )

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['tune', channel] if channel == self.anchor and self.anchor_reading is None:
                self.anchor_reading = self.tones[self.channels.index(channel)]
                return f'Absolute tone at {channel.upper()}: {self.anchor_reading}.'
            case ['listen', left, right]:
                if len(left) != 1 or len(right) != 1 or left not in self.channels or right not in self.channels:
                    return None
                first, last = sorted((left, right))
                start = self.channels.index(first)
                end = self.channels.index(last)
                if end - start != 1 or (first, last) in self.steps:
                    return None
                step = (self.tones[end] - self.tones[start]) % 4
                self.steps[first, last] = step
                return f'From {first.upper()} to {last.upper()}: +{step} (wrap after 3).'
            case ['sync', digits] if len(digits) == len(self.tones) and set(digits) <= set(TONES):
                if list(map(int, digits)) != self.tones:
                    return 'Signal still distorted. Read the anchor and check the pitch steps.'
                self.band += 1
                if self.band == len(SIZES):
                    self.won = True
                    return 'All three bands are in phase. Signal recovered.'
                self.reset_band()
                return f'Band {self.band}/3 in phase. A wider band is now audible.'
        return None
