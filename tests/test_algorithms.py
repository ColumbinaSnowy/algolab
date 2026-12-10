"""Correctness tests for every algorithm. Run with:  python -m unittest -v"""

import random
import unittest

from simulator.algorithms.pathfinding import (PATH_ALGORITHMS, WEIGHT_COST, Grid,
                                              generate_maze, run_pathfinding)
from simulator.algorithms.searching import SEARCH_ALGORITHMS, run_search
from simulator.algorithms.sorting import SORTING_ALGORITHMS, count_operations


class SortingTests(unittest.TestCase):
    CASES = [[], [1], [2, 1], [5, 5, 5], list(range(30)), list(range(30, 0, -1))]

    def test_all_algorithms_sort_correctly(self):
        rng = random.Random(42)
        cases = self.CASES + [[rng.randint(1, 50) for _ in range(rng.randint(2, 120))]
                              for _ in range(40)]
        for name, alg in SORTING_ALGORITHMS.items():
            for case in cases:
                data = list(case)
                count_operations(alg.func, data)
                self.assertEqual(data, sorted(case), f"{name} failed on {case}")

    def test_event_indices_are_valid(self):
        data = [9, 3, 7, 1, 8, 2]
        for name, alg in SORTING_ALGORITHMS.items():
            arr = list(data)
            for event in alg.func(arr):
                for idx in event[1:]:
                    self.assertTrue(0 <= idx < len(arr), f"{name} produced bad event {event}")

    def test_insertion_sort_is_linear_on_sorted_input(self):
        counts = count_operations(SORTING_ALGORITHMS["Insertion Sort"].func, list(range(100)))
        self.assertEqual(counts["compare"], 99)
        self.assertEqual(counts["swap"], 0)


class SearchingTests(unittest.TestCase):
    def test_finds_every_present_value_and_rejects_absent(self):
        rng = random.Random(7)
        for _ in range(30):
            data = sorted(rng.sample(range(1, 400), rng.randint(1, 80)))
            absent = [v for v in range(0, 402) if v not in data][:20]
            for name, alg in SEARCH_ALGORITHMS.items():
                for v in data:
                    index, _ = run_search(alg.func, data, v)
                    self.assertEqual(data[index], v, f"{name} wrong index for {v}")
                for v in absent:
                    index, _ = run_search(alg.func, data, v)
                    self.assertIsNone(index, f"{name} claimed to find {v}")

    def test_binary_search_is_logarithmic(self):
        data = list(range(1024))
        worst = max(run_search(SEARCH_ALGORITHMS["Binary Search"].func, data, v)[1] for v in data)
        self.assertLessEqual(worst, 11)


class PathfindingTests(unittest.TestCase):
    def _random_grid(self, rng):
        grid = Grid(15, 25)
        for cell in grid.all_cells():
            roll = rng.random()
            if roll < 0.2:
                grid.walls.add(cell)
            elif roll < 0.35:
                grid.weights[cell] = WEIGHT_COST
        start, goal = (0, 0), (14, 24)
        grid.walls.discard(start)
        grid.walls.discard(goal)
        return grid, start, goal

    def test_dijkstra_and_astar_agree_on_cost(self):
        rng = random.Random(3)
        for _ in range(40):
            grid, start, goal = self._random_grid(rng)
            d = run_pathfinding(PATH_ALGORITHMS["Dijkstra"].func, grid, start, goal)
            a = run_pathfinding(PATH_ALGORITHMS["A* Search"].func, grid, start, goal)
            self.assertEqual(d["cost"], a["cost"])
            if d["cost"] is not None:
                self.assertLessEqual(a["visited"], d["visited"])
                for name, alg in PATH_ALGORITHMS.items():
                    other = run_pathfinding(alg.func, grid, start, goal)
                    self.assertIsNotNone(other["cost"], f"{name} missed a reachable goal")
                    self.assertGreaterEqual(other["cost"], d["cost"])

    def test_bfs_finds_fewest_moves_on_open_grid(self):
        grid = Grid(10, 10)
        result = run_pathfinding(PATH_ALGORITHMS["Breadth-First Search"].func, grid, (0, 0), (9, 9))
        self.assertEqual(result["steps"], 18)

    def test_blocked_goal_reports_no_path(self):
        grid = Grid(5, 5)
        grid.walls |= {(3, 4), (4, 3), (3, 3)}
        for alg in PATH_ALGORITHMS.values():
            self.assertIsNone(run_pathfinding(alg.func, grid, (0, 0), (4, 4))["steps"])

    def test_maze_is_fully_connected(self):
        grid = Grid(23, 45)
        for _ in generate_maze(grid, random.Random(1)):
            pass
        open_cells = [c for c in grid.all_cells() if c not in grid.walls]
        for r, c in open_cells:
            self.assertTrue(0 < r < 22 and 0 < c < 44, "maze must keep a solid border")
        result = run_pathfinding(PATH_ALGORITHMS["Breadth-First Search"].func, grid, (1, 1), (21, 43))
        self.assertIsNotNone(result["steps"])
        # A perfect maze is a tree: edges = cells - 1.
        edges = sum(1 for cell in open_cells for n in grid.neighbors(cell)) // 2
        self.assertEqual(edges, len(open_cells) - 1)


if __name__ == "__main__":
    unittest.main()
