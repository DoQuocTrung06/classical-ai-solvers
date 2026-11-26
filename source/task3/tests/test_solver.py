import unittest
from pathlib import Path

from kakuro import KakuroBoard, KakuroCSP, KakuroSolver, SolverConfig, sum_combinations
from kakuro.inference import INFERENCES
from kakuro.solver import VALUE_ORDERS, VARIABLE_ORDERS

PUZZLES = sorted((Path(__file__).resolve().parent.parent / "puzzles").glob("*.txt"))


class SumCombinationTest(unittest.TestCase):
    def test_known_combinations(self):
        self.assertEqual(sum_combinations(3, 2), (frozenset({1, 2}),))
        self.assertEqual(sum_combinations(17, 2), (frozenset({8, 9}),))
        self.assertEqual(sum_combinations(45, 9), (frozenset(range(1, 10)),))
        self.assertEqual(len(sum_combinations(10, 3)), 4)

    def test_impossible_sum(self):
        self.assertEqual(sum_combinations(2, 2), ())


class BoardTest(unittest.TestCase):
    def test_parse_small_board(self):
        board = KakuroBoard.from_text("#  3\\  4\\\n\\3  .  .\n\\4  .  .")
        self.assertEqual(len(board.white_cells), 4)
        self.assertEqual(len(board.runs), 4)

    def test_rejects_uncovered_cell(self):
        with self.assertRaises(ValueError):
            KakuroBoard.from_text("# #\n# .")


class RevisePropagationTest(unittest.TestCase):
    def test_two_cell_run_with_sum_three(self):
        board = KakuroBoard.from_text("#  3\\  4\\\n\\3  .  .\n\\4  .  .")
        csp = KakuroCSP(board)
        domains = csp.initial_domains()
        self.assertEqual(domains[(1, 1)], {1, 2})
        self.assertEqual(domains[(1, 2)], {1})
        self.assertEqual(domains[(2, 2)], {1, 3})

        for run in csp.constraints:
            self.assertIsNotNone(csp.revise(run, domains))
        self.assertEqual(domains[(1, 1)], {2})
        self.assertEqual(domains[(2, 2)], {3})


class SolverTest(unittest.TestCase):
    def test_all_puzzles_all_configs(self):
        for path in PUZZLES:
            board = KakuroBoard.from_file(path)
            csp = KakuroCSP(board)
            for inference in INFERENCES:
                for variable in VARIABLE_ORDERS:
                    for value in VALUE_ORDERS:
                        if inference == "none" and len(csp.variables) > 20:
                            continue
                        config = SolverConfig(inference, variable, value)
                        with self.subTest(puzzle=board.name, config=config.label):
                            solver = KakuroSolver(csp, config, time_limit=20)
                            solution = solver.solve()
                            self.assertIsNotNone(solution)
                            self.assertTrue(csp.is_solution(solution))

    def test_puzzles_have_unique_solution(self):
        for path in PUZZLES:
            csp = KakuroCSP(KakuroBoard.from_file(path))
            with self.subTest(puzzle=path.stem):
                self.assertEqual(KakuroSolver(csp).count_solutions(2), 1)

    def test_shuffled_variable_order_gives_same_solution(self):
        for path in PUZZLES:
            csp = KakuroCSP(KakuroBoard.from_file(path))
            reference = KakuroSolver(csp).solve()
            for seed in range(5):
                with self.subTest(puzzle=path.stem, seed=seed):
                    self.assertEqual(KakuroSolver(csp, seed=seed).solve(), reference)

    def test_unsolvable_board(self):
        board = KakuroBoard.from_text("#  3\\  3\\\n\\3  .  .\n\\4  .  .")
        solver = KakuroSolver(KakuroCSP(board))
        self.assertIsNone(solver.solve())
        self.assertFalse(solver.stats.solved)


if __name__ == "__main__":
    unittest.main()
