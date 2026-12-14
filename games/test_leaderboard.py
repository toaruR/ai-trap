import io
import runpy
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
from unittest.mock import patch

from courier import Courier
from leaderboard import Run, ScoreStore, format_time, personal_record, rivals, score, score_order, standings, time_order
from vault import Vault


ARCADE = runpy.run_path(str(Path(__file__).with_name('__main__.py')), run_name='arcade_test')
MAIN = ARCADE['main']
PLAY = ARCADE['play']


def vault_moves(seed: int) -> str:
    game = Vault(Random(seed))
    moves = []
    while not game.won:
        move = f'try {game.code}'
        moves.append(move)
        game.act(move.split())
    return '\n'.join(moves) + '\n'


class Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


class LeaderboardTests(unittest.TestCase):
    def setUp(self):
        workdir = tempfile.TemporaryDirectory()
        self.addCleanup(workdir.cleanup)
        self.path = Path(workdir.name, 'scores with #.sqlite3')
        self.store = ScoreStore(self.path)

    def test_every_game_has_ranked_challenges_without_creating_a_file(self):
        for name, game in ARCADE['GAMES'].items():
            with self.subTest(game=name):
                targets = rivals(name)
                self.assertEqual(len(targets), 4)
                self.assertEqual(len({entry.player for entry in targets}), 4)
                self.assertTrue(all(0 < entry.turns <= game.limit for entry in targets))
                self.assertEqual(len({score(entry, game.limit) for entry in targets}), 4)
                output = io.StringIO()
                self.assertEqual(MAIN(['--rank', name, '--scores', str(self.path)], io.StringIO(), output), 0)
                self.assertIn('High scores\n', output.getvalue())
                self.assertIn('Fastest clears\n', output.getvalue())
                for entry in targets:
                    self.assertIn(entry.player, output.getvalue())
                self.assertNotIn('preset', output.getvalue().lower())
        self.assertFalse(self.path.exists())

    def test_score_and_speed_keep_independent_records_and_tie_ranks(self):
        slower = Run('NOVA', 8, 66_000)
        faster = Run('NOVA', 12, 9_000)
        tied = Run('VEGA', 8, 66_000)
        records = [slower, faster, tied, Run('POLARIS', 17, 69_876)]
        scores = standings(records, lambda run: score_order(run, 20))
        speeds = standings(records, time_order)
        self.assertEqual(score(slower, 20), 1_354)
        self.assertEqual(personal_record(scores, 'NOVA'), (1, slower))
        self.assertEqual(personal_record(speeds, 'NOVA'), (1, faster))
        self.assertEqual([rank for rank, _ in scores], [1, 1, 3])
        self.assertEqual(format_time(69_876), '1:09.876')

    def test_concurrent_clears_preserve_every_run(self):
        runs = [Run(f'PLAYER{i}', 10 + i, 723 + i) for i in range(12)]
        with ThreadPoolExecutor(max_workers=6) as pool:
            previous_counts = list(pool.map(lambda run: len(self.store.record('vault', run)), runs))
        self.assertEqual(sorted(previous_counts), list(range(len(runs))))
        self.assertCountEqual(ScoreStore(self.path).history('vault'), runs)
        self.assertEqual(ScoreStore(self.path).history('sonar'), [])

    def test_real_clear_records_elapsed_time_and_reappears_in_rankings(self):
        seed = 42
        actions = io.StringIO('look\nhelp\nrank\n' + vault_moves(seed))
        output = io.StringIO()
        timer = iter((42_000_000_000, 115_456_000_000))
        self.assertTrue(PLAY('vault', Vault(Random(seed)), actions, output, self.store, 'NOVA', lambda: next(timer)))
        self.assertEqual(self.store.history('vault'), [Run('NOVA', 3, 73_456)])
        self.assertIn('Time: 1:13.456', output.getvalue())
        self.assertIn('New personal score record!', output.getvalue())
        self.assertIn('New personal fastest clear!', output.getvalue())
        self.assertIn('Your score rank #1', output.getvalue())
        rankings = io.StringIO()
        MAIN(['--rank', 'vault', '--scores', str(self.path)], io.StringIO(), rankings)
        self.assertIn('NOVA', rankings.getvalue())
        self.assertIn('1:13.456', rankings.getvalue())

    def test_quit_and_turn_limit_never_submit(self):
        for actions, completed in (('quit\n', False), ('wait\n' * Courier.limit, True)):
            timer = iter((0, 5_000_000_000))
            output = io.StringIO()
            result = PLAY('courier', Courier(Random(0)), io.StringIO(actions), output,
                          self.store, 'YOU', lambda: next(timer))
            self.assertEqual(result, completed)
            self.assertIn('Time: 0:05.000', output.getvalue())
            self.assertFalse(self.path.exists())

    def test_retry_in_terminal_creates_a_new_ranked_board(self):
        input_stream = Terminal(vault_moves(1) + 'rank\nr\n' + vault_moves(2) + '\n')
        output = io.StringIO()
        seeds = iter((Random(1), Random(2)))
        with patch.dict(MAIN.__globals__, SystemRandom=lambda: next(seeds)):
            MAIN(['vault', '--player', 'nova', '--scores', str(self.path)], input_stream, output)
        self.assertEqual(output.getvalue().count('GAME CLEARED in 3 turns.'), 2)
        self.assertIn('Museum Vault | Rankings', output.getvalue())
        self.assertEqual([run.player for run in self.store.history('vault')], ['NOVA', 'NOVA'])

    def test_unavailable_scores_do_not_prevent_a_clear(self):
        self.path.write_bytes(b'not a database')
        timer = iter((0, 7_000_000_000))
        output = io.StringIO()
        result = PLAY('vault', Vault(Random(42)), io.StringIO(vault_moves(42)), output,
                      self.store, 'YOU', lambda: next(timer))
        self.assertTrue(result)
        self.assertIn('GAME CLEARED', output.getvalue())
        self.assertIn('The local record could not be saved.', output.getvalue())
        self.assertEqual(self.path.read_bytes(), b'not a database')


if __name__ == '__main__':
    unittest.main()
