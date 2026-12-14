from random import Random

from engine import Game


DIGITS = '123456'
SIZES = (3, 4, 5)


class Vault(Game):
    title = 'Museum Vault'
    teaser = 'The first lock has only three dials. Open it to see the next.'
    goal = 'Open three combination locks to recover the museum exhibit.'
    commands = 'try DIGITS (e.g. try 123). Choose different digits from 1 to 6.'
    limit = 36

    def __init__(self, rng: Random):
        super().__init__(rng)
        self.level = 0
        self.reset_lock()

    def reset_lock(self) -> None:
        self.code = ''.join(self.rng.sample(DIGITS, SIZES[self.level]))
        self.clues: list[str] = []

    def view(self) -> str:
        summary = f'Lock {self.level + 1}/3 | {len(self.code)} dials | {len(self.clues)} attempts on this lock'
        if self.clues:
            return f'{summary}\nRecent attempts: {"; ".join(self.clues[-3:])}'
        example = DIGITS[:len(self.code)]
        return f'{summary}\nTry {example} to learn which digits and positions match.'

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['try', digits] if len(digits) == len(self.code):
                if len(set(digits)) != len(digits) or not set(digits) <= set(DIGITS):
                    return None
                if digits == self.code:
                    self.level += 1
                    if self.level == len(SIZES):
                        self.won = True
                        return 'The final lock clicks. Exhibit recovered.'
                    self.reset_lock()
                    return f'Lock {self.level}/3 opened. A larger lock slides into view.'
                exact = sum(a == b for a, b in zip(digits, self.code))
                misplaced = len(set(digits) & set(self.code)) - exact
                clue = f'{exact} exact, {misplaced} misplaced'
                self.clues.append(f'{digits} ({clue})')
                return clue
        return None
