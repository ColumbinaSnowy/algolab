"""Grid path-finding and maze generation, written as generators.

Event vocabulary (search)
-------------------------
("frontier", cell)      cell was discovered and added to the open set
("visit", cell)         cell was taken out of the open set and expanded
("path", cell)          cell is part of the final path (emitted start -> goal)
("done", steps, cost)   path found: number of moves and total terrain cost
("no_path",)            the goal cannot be reached

Event vocabulary (maze)
-----------------------
("reset",)              the whole grid was turned into walls
("carve", cell)         cell was turned into an open passage
("current", cell)       the backtracking "digger" is now at cell
"""

import heapq
import random
from collections import deque
from dataclasses import dataclass
from itertools import count
from typing import Callable, Dict, Generator, Iterator, List, Optional, Set, Tuple

Cell = Tuple[int, int]
PathGenerator = Generator[Tuple, None, None]

WEIGHT_COST = 5  # cost of stepping onto a "mud" cell (normal cells cost 1)


class Grid:
    """A rectangular grid with walls (impassable) and weighted cells (mud)."""

    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols
        self.walls: Set[Cell] = set()
        self.weights: Dict[Cell, int] = {}

    def in_bounds(self, cell: Cell) -> bool:
        r, c = cell
        return 0 <= r < self.rows and 0 <= c < self.cols

    def passable(self, cell: Cell) -> bool:
        return cell not in self.walls

    def neighbors(self, cell: Cell) -> Iterator[Cell]:
        r, c = cell
        for dr, dc in ((-1, 0), (0, 1), (1, 0), (0, -1)):  # up, right, down, left
            nxt = (r + dr, c + dc)
            if self.in_bounds(nxt) and self.passable(nxt):
                yield nxt

    def cost(self, cell: Cell) -> int:
        return self.weights.get(cell, 1)

    def all_cells(self) -> Iterator[Cell]:
        for r in range(self.rows):
            for c in range(self.cols):
                yield (r, c)


def manhattan(a: Cell, b: Cell) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _emit_path(grid: Grid, came_from: Dict[Cell, Optional[Cell]], goal: Cell) -> PathGenerator:
    path: List[Cell] = []
    cell: Optional[Cell] = goal
    while cell is not None:
        path.append(cell)
        cell = came_from[cell]
    path.reverse()
    for cell in path:
        yield ("path", cell)
    cost = sum(grid.cost(cell) for cell in path[1:])
    yield ("done", len(path) - 1, cost)


# --------------------------------------------------------------------------- #
# Search algorithms
# --------------------------------------------------------------------------- #
def bfs(grid: Grid, start: Cell, goal: Cell) -> PathGenerator:
    frontier = deque([start])
    came_from: Dict[Cell, Optional[Cell]] = {start: None}
    yield ("frontier", start)
    while frontier:
        current = frontier.popleft()
        yield ("visit", current)
        if current == goal:
            yield from _emit_path(grid, came_from, goal)
            return
        for nxt in grid.neighbors(current):
            if nxt not in came_from:
                came_from[nxt] = current
                frontier.append(nxt)
                yield ("frontier", nxt)
    yield ("no_path",)


def dfs(grid: Grid, start: Cell, goal: Cell) -> PathGenerator:
    stack = [start]
    came_from: Dict[Cell, Optional[Cell]] = {start: None}
    visited: Set[Cell] = set()
    yield ("frontier", start)
    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        yield ("visit", current)
        if current == goal:
            yield from _emit_path(grid, came_from, goal)
            return
        # Reverse so that "up" is explored first (it ends up on top of the stack).
        for nxt in reversed(list(grid.neighbors(current))):
            if nxt not in visited:
                came_from[nxt] = current
                stack.append(nxt)
                yield ("frontier", nxt)
    yield ("no_path",)


def _best_first(grid: Grid, start: Cell, goal: Cell,
                priority: Callable[[int, Cell], float]) -> PathGenerator:
    """Shared engine for Dijkstra, A* and Greedy best-first search.

    ``priority(g, cell)`` decides the order: g is the cost so far.
    """
    tie = count()  # tie-breaker so heapq never compares cells
    g_cost: Dict[Cell, int] = {start: 0}
    came_from: Dict[Cell, Optional[Cell]] = {start: None}
    open_heap = [(priority(0, start), next(tie), start)]
    closed: Set[Cell] = set()
    yield ("frontier", start)
    while open_heap:
        _, _, current = heapq.heappop(open_heap)
        if current in closed:
            continue
        closed.add(current)
        yield ("visit", current)
        if current == goal:
            yield from _emit_path(grid, came_from, goal)
            return
        for nxt in grid.neighbors(current):
            new_cost = g_cost[current] + grid.cost(nxt)
            if nxt not in closed and (nxt not in g_cost or new_cost < g_cost[nxt]):
                g_cost[nxt] = new_cost
                came_from[nxt] = current
                heapq.heappush(open_heap, (priority(new_cost, nxt), next(tie), nxt))
                yield ("frontier", nxt)
    yield ("no_path",)


def dijkstra(grid: Grid, start: Cell, goal: Cell) -> PathGenerator:
    yield from _best_first(grid, start, goal, lambda g, cell: g)


def a_star(grid: Grid, start: Cell, goal: Cell) -> PathGenerator:
    # Small tie-break toward the goal keeps A* from exploring equal-cost plateaus.
    yield from _best_first(grid, start, goal,
                           lambda g, cell: g + manhattan(cell, goal) * 1.0001)


def greedy_best_first(grid: Grid, start: Cell, goal: Cell) -> PathGenerator:
    yield from _best_first(grid, start, goal, lambda g, cell: manhattan(cell, goal))


@dataclass(frozen=True)
class PathAlgorithm:
    name: str
    func: Callable[[Grid, Cell, Cell], PathGenerator]
    uses_weights: bool
    guarantees: str
    description: str


PATH_ALGORITHMS: Dict[str, PathAlgorithm] = {
    alg.name: alg
    for alg in [
        PathAlgorithm(
            "Breadth-First Search", bfs, False, "Shortest path (fewest moves)",
            "Explores in rings around the start using a queue. Finds the path with "
            "the fewest moves but ignores mud cost."),
        PathAlgorithm(
            "Depth-First Search", dfs, False, "No guarantee",
            "Dives as deep as possible using a stack before backing up. Fast to "
            "write, but its paths are often long and winding."),
        PathAlgorithm(
            "Dijkstra", dijkstra, True, "Cheapest path",
            "Always expands the cell with the lowest total cost so far (priority "
            "queue). Walks around mud when that is cheaper."),
        PathAlgorithm(
            "A* Search", a_star, True, "Cheapest path",
            "Dijkstra plus a 'compass': priority = cost so far + Manhattan distance "
            "to the goal. Same answer, far fewer cells explored."),
        PathAlgorithm(
            "Greedy Best-First", greedy_best_first, True, "No guarantee",
            "Only looks at the distance to the goal. Very fast in open space but "
            "can be fooled by walls and mud."),
    ]
}


def run_pathfinding(func: Callable[[Grid, Cell, Cell], PathGenerator], grid: Grid,
                    start: Cell, goal: Cell) -> Dict[str, Optional[int]]:
    """Run a path-finding generator to completion and summarise the result."""
    visited = 0
    result: Dict[str, Optional[int]] = {"visited": 0, "steps": None, "cost": None}
    for event in func(grid, start, goal):
        if event[0] == "visit":
            visited += 1
        elif event[0] == "done":
            result["steps"], result["cost"] = event[1], event[2]
    result["visited"] = visited
    return result


# --------------------------------------------------------------------------- #
# Maze generation (recursive backtracker, written with an explicit stack)
# --------------------------------------------------------------------------- #
def generate_maze(grid: Grid, rng: Optional[random.Random] = None) -> PathGenerator:
    """Carve a perfect maze into ``grid`` (mutates it) using backtracking.

    Passages live on odd coordinates; the cells between them are knocked down
    as the digger moves. When the digger is stuck it *backtracks* - the same
    idea as the N-Queens solver.
    """
    rng = rng or random.Random()
    grid.weights.clear()
    grid.walls = set(grid.all_cells())
    yield ("reset",)

    start = (1, 1)
    grid.walls.discard(start)
    yield ("carve", start)
    stack = [start]
    while stack:
        r, c = stack[-1]
        yield ("current", (r, c))
        options = [
            (r + dr, c + dc)
            for dr, dc in ((-2, 0), (0, 2), (2, 0), (0, -2))
            if 0 < r + dr < grid.rows - 1 and 0 < c + dc < grid.cols - 1
            and (r + dr, c + dc) in grid.walls
        ]
        if options:
            nr, nc = rng.choice(options)
            between = ((r + nr) // 2, (c + nc) // 2)
            grid.walls.discard(between)
            yield ("carve", between)
            grid.walls.discard((nr, nc))
            yield ("carve", (nr, nc))
            stack.append((nr, nc))
        else:
            stack.pop()  # dead end -> backtrack
