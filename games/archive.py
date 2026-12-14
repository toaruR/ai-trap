from random import Random
from string import ascii_lowercase

from engine import Game


SIZES = (5, 7)


class Archive(Game):
    title = 'Archive of First Light'
    teaser = 'Two rolls of unlabeled negatives. A scanner can tell which frame came first.'
    goal = 'Reconstruct each roll from oldest to newest. The scanner compares two frames at a time.'
    commands = 'compare FRAME FRAME | file SEQUENCE (e.g. file abcde for five frames).'
    limit = 32

    def __init__(self, rng: Random):
        super().__init__(rng)
        self.roll = 0
        self.reset_roll()

    def reset_roll(self) -> None:
        self.frames = ascii_lowercase[:SIZES[self.roll]]
        self.order = ''.join(self.rng.sample(self.frames, len(self.frames)))
        self.notes: dict[tuple[str, str], str] = {}
        self.guesses: set[str] = set()

    def view(self) -> str:
        notes = ', '.join(self.notes.values())
        return (
            f'Roll {self.roll + 1}/2 | Frames: {" ".join(self.frames.upper())}\n'
            f'Confirmed older -> newer: {notes or "none"}'
        )

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['compare', left, right]:
                if len(left) != 1 or len(right) != 1 or left == right:
                    return None
                if left not in self.frames or right not in self.frames:
                    return None
                first, second = sorted((left, right))
                pair = first, second
                if pair in self.notes:
                    return None
                older, newer = sorted(pair, key=self.order.index)
                self.notes[pair] = f'{older.upper()}->{newer.upper()}'
                return f'{older.upper()} is older than {newer.upper()}.'
            case ['file', sequence] if sequence not in self.guesses:
                if len(sequence) != len(self.frames) or set(sequence) != set(self.frames):
                    return None
                if sequence != self.order:
                    self.guesses.add(sequence)
                    correct = sum(a == b for a, b in zip(sequence, self.order))
                    return f'Order rejected. {correct} frames were in the correct position.'
                self.roll += 1
                if self.roll == len(SIZES):
                    self.won = True
                    return 'Both rolls filed. The chronology is intact.'
                self.reset_roll()
                return 'Roll 1/2 filed. The second roll has seven frames.'
        return None
