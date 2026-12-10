"""Path-finding playground: draw walls and mud, generate mazes, race algorithms."""

import random
import tkinter as tk
from tkinter import ttk
from typing import Dict, Optional

from ..algorithms.pathfinding import (PATH_ALGORITHMS, WEIGHT_COST, Cell, Grid,
                                      generate_maze, run_pathfinding)
from .common import PALETTE, Animator, PlaybackControls, legend, show_table

TOOLS = [("wall", "🧱 Wall"), ("weight", f"🟫 Mud (cost {WEIGHT_COST})"),
         ("erase", "🧽 Eraser"), ("start", "🟢 Move start"), ("goal", "🔴 Move goal")]


class PathfindingTab(ttk.Frame):
    ROWS, COLS = 23, 45  # odd sizes so the maze generator fits perfectly

    def __init__(self, master, cell_size: int = 20):
        super().__init__(master, padding=10)
        self.cell = cell_size
        self.rng = random.Random()
        self.grid = Grid(self.ROWS, self.COLS)
        self.start: Cell = (self.ROWS // 2, 6)
        self.goal: Cell = (self.ROWS // 2, self.COLS - 7)
        self.visual: Dict[Cell, str] = {}  # cell -> frontier / visited / path
        self.current: Optional[Cell] = None
        self.mode: Optional[str] = None    # "search" or "maze" while a task runs
        self.live = False                  # after a finished search, edits re-solve instantly
        self.drag: Optional[str] = None
        self.stats = {"visited": 0, "steps": None, "cost": None}

        self.animator = Animator(self, lambda: None, on_state=lambda: self.controls.refresh())
        self.algo = tk.StringVar(value="A* Search")
        self.tool = tk.StringVar(value="wall")
        self.status = tk.StringVar()
        self.stats_var = tk.StringVar()

        # ---- left: controls -------------------------------------------------
        side = ttk.Frame(self, width=290)
        side.pack(side="left", fill="y", padx=(0, 10))

        box = ttk.LabelFrame(side, text="Algorithm", padding=8)
        box.pack(fill="x")
        cb = ttk.Combobox(box, textvariable=self.algo, values=list(PATH_ALGORITHMS), state="readonly")
        cb.pack(fill="x")
        cb.bind("<<ComboboxSelected>>", lambda _e: self._on_algo_change())
        self.algo_info = ttk.Label(box, wraplength=250, style="Muted.TLabel", justify="left")
        self.algo_info.pack(anchor="w", pady=(6, 0))

        box = ttk.LabelFrame(side, text="Drawing tool (left-click & drag)", padding=8)
        box.pack(fill="x", pady=8)
        for value, text in TOOLS:
            ttk.Radiobutton(box, text=text, value=value, variable=self.tool).pack(anchor="w")
        ttk.Label(box, text="Right-click erases. Drag the start/goal\nto move them.",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 0))

        box = ttk.LabelFrame(side, text="Board", padding=8)
        box.pack(fill="x")
        ttk.Button(box, text="🌀 Generate maze (backtracking)", command=self.make_maze).pack(fill="x")
        ttk.Button(box, text="🎲 Random walls & mud", command=self.random_board).pack(fill="x", pady=4)
        ttk.Button(box, text="🗑 Clear board", command=self.clear_board).pack(fill="x")

        self.controls = PlaybackControls(side, self.animator, self.toggle, self.step,
                                         self.clear_path, reset_label="Clear path")
        self.controls.pack(fill="x", pady=8)
        ttk.Button(side, text="📊 Compare all algorithms", command=self.compare_all).pack(fill="x")

        # ---- right: grid --------------------------------------------------------
        main = ttk.Frame(self)
        main.pack(side="left", fill="both", expand=True)
        legend(main, [(PALETTE["start"], "Start"), (PALETTE["goal"], "Goal"), (PALETTE["wall"], "Wall"),
                      (PALETTE["weight"], "Mud"), (PALETTE["frontier"], "Frontier"),
                      (PALETTE["visited"], "Visited"), (PALETTE["current"], "Current"),
                      (PALETTE["path"], "Path")]).pack(fill="x", pady=(0, 6))
        card = ttk.Frame(main, style="Card.TFrame", padding=8)
        card.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(card, width=self.COLS * self.cell + 1, height=self.ROWS * self.cell + 1,
                                bg=PALETTE["gridline"], highlightthickness=0)
        self.canvas.pack(pady=4)
        ttk.Label(card, textvariable=self.stats_var, style="Card.TLabel").pack(anchor="w")
        ttk.Label(main, textvariable=self.status, style="Status.TLabel").pack(anchor="w", pady=(6, 0))

        self.rects = {}
        for cell in self.grid.all_cells():
            r, c = cell
            x, y = c * self.cell + 1, r * self.cell + 1
            self.rects[cell] = self.canvas.create_rectangle(
                x, y, x + self.cell - 1, y + self.cell - 1, outline="", fill=PALETTE["empty"])
        self.canvas.bind("<Button-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", lambda _e: setattr(self, "drag", None))
        self.canvas.bind("<Button-3>", lambda e: self._paint_at(e, "erase"))
        self.canvas.bind("<B3-Motion>", lambda e: self._paint_at(e, "erase"))

        self._on_algo_change()
        self.repaint_all()
        self.status.set("Draw some walls or generate a maze, then press Play.")

    # ---- drawing -------------------------------------------------------------
    def _colour(self, cell: Cell) -> str:
        if cell == self.start:
            return PALETTE["start"]
        if cell == self.goal:
            return PALETTE["goal"]
        if cell in self.grid.walls:
            return PALETTE["wall"]
        state = self.visual.get(cell)
        heavy = cell in self.grid.weights
        if state == "path":
            return PALETTE["path"]
        if cell == self.current:
            return PALETTE["current"]
        if state == "visited":
            return PALETTE["visited_w" if heavy else "visited"]
        if state == "frontier":
            return PALETTE["frontier_w" if heavy else "frontier"]
        return PALETTE["weight" if heavy else "empty"]

    def paint(self, cell: Cell) -> None:
        self.canvas.itemconfig(self.rects[cell], fill=self._colour(cell))

    def repaint_all(self) -> None:
        for cell in self.rects:
            self.paint(cell)
        self._update_stats()

    def _set_current(self, cell: Optional[Cell]) -> None:
        old, self.current = self.current, cell
        if old is not None:
            self.paint(old)
        if cell is not None:
            self.paint(cell)

    def _update_stats(self) -> None:
        s = self.stats
        frontier = sum(1 for v in self.visual.values() if v == "frontier")
        path = "-" if s["steps"] is None else s["steps"]
        cost = "-" if s["cost"] is None else s["cost"]
        self.stats_var.set(f"Visited: {s['visited']}    Frontier: {frontier}    "
                           f"Path length: {path}    Path cost: {cost}    "
                           f"Walls: {len(self.grid.walls)}    Mud: {len(self.grid.weights)}")

    # ---- editing -------------------------------------------------------------
    def _cell_at(self, event) -> Optional[Cell]:
        r, c = (event.y - 1) // self.cell, (event.x - 1) // self.cell
        return (r, c) if self.grid.in_bounds((r, c)) else None

    def _on_press(self, event) -> None:
        cell = self._cell_at(event)
        if cell is None:
            return
        if cell == self.start:
            self.drag = "start"
        elif cell == self.goal:
            self.drag = "goal"
        else:
            self.drag = "paint"
        self._on_drag(event)

    def _on_drag(self, event) -> None:
        if self.drag in ("start", "goal"):
            cell = self._cell_at(event)
            if cell is not None:
                self._apply(cell, self.drag)
        elif self.drag == "paint":
            self._paint_at(event, self.tool.get())

    def _paint_at(self, event, tool: str) -> None:
        cell = self._cell_at(event)
        if cell is not None:
            self._apply(cell, tool)

    def _apply(self, cell: Cell, tool: str) -> None:
        if self.mode == "maze" and self.animator.has_task:
            self.status.set("Please wait for the maze to finish (or press Pause, then Clear board).")
            return
        changed = []
        if tool in ("start", "goal"):
            if cell in (self.start, self.goal):
                return
            old = self.start if tool == "start" else self.goal
            setattr(self, tool, cell)
            self.grid.walls.discard(cell)
            changed = [old, cell]
        elif cell in (self.start, self.goal):
            return
        elif tool == "wall" and cell not in self.grid.walls:
            self.grid.walls.add(cell)
            self.grid.weights.pop(cell, None)
            changed = [cell]
        elif tool == "weight" and cell not in self.grid.weights:
            self.grid.walls.discard(cell)
            self.grid.weights[cell] = WEIGHT_COST
            changed = [cell]
        elif tool == "erase" and (cell in self.grid.walls or cell in self.grid.weights):
            self.grid.walls.discard(cell)
            self.grid.weights.pop(cell, None)
            changed = [cell]
        if not changed:
            return
        self._after_edit(changed)

    def _after_edit(self, changed) -> None:
        if self.live:
            self.solve_instantly()  # live mode: re-solve on every edit
        else:
            self.clear_path()
            for cell in changed:
                self.paint(cell)
            self._update_stats()

    # ---- board actions -----------------------------------------------------------
    def clear_path(self) -> None:
        self.animator.set_task(None)
        self.mode = None
        self.live = False
        self._clear_visual()
        self.status.set("Path cleared. Press Play to search again.")

    def _clear_visual(self) -> None:
        dirty = list(self.visual)
        self.visual.clear()
        self._set_current(None)
        for cell in dirty:
            self.paint(cell)
        self.stats = {"visited": 0, "steps": None, "cost": None}
        self._update_stats()

    def clear_board(self) -> None:
        self.animator.set_task(None)
        self.mode = None
        self.live = False
        self.grid.walls.clear()
        self.grid.weights.clear()
        self.visual.clear()
        self.current = None
        self.stats = {"visited": 0, "steps": None, "cost": None}
        self.repaint_all()
        self.status.set("Board cleared.")

    def random_board(self) -> None:
        self.clear_board()
        for cell in self.grid.all_cells():
            if cell in (self.start, self.goal):
                continue
            roll = self.rng.random()
            if roll < 0.25:
                self.grid.walls.add(cell)
            elif roll < 0.37:
                self.grid.weights[cell] = WEIGHT_COST
        self.repaint_all()
        self.status.set("Random board ready. Compare BFS (ignores mud) with Dijkstra / A* (avoids mud).")

    def make_maze(self) -> None:
        self.clear_board()
        self.start, self.goal = (1, 1), (self.ROWS - 2, self.COLS - 2)
        self.gen = generate_maze(self.grid, self.rng)
        self.mode = "maze"
        self.animator.set_task(self._step, on_finish=self._on_finish)
        self.status.set("Carving a maze with recursive backtracking: dig forward, back up at dead ends…")
        self.animator.play()

    # ---- search ------------------------------------------------------------------
    def _on_algo_change(self) -> None:
        alg = PATH_ALGORITHMS[self.algo.get()]
        weights = "uses mud cost" if alg.uses_weights else "ignores mud cost"
        self.algo_info.config(text=f"{alg.description}\n\nGuarantee: {alg.guarantees} ({weights}).")
        if self.live:
            self.solve_instantly()

    def _start_search(self) -> None:
        self._clear_visual()
        self.live = False
        self.gen = PATH_ALGORITHMS[self.algo.get()].func(self.grid, self.start, self.goal)
        self.mode = "search"
        self.animator.set_task(self._step, on_finish=self._on_finish)
        self.status.set(f"Running {self.algo.get()}…")

    def toggle(self) -> None:
        if not self.animator.has_task:
            self._start_search()
        self.animator.toggle()

    def step(self) -> None:
        if not self.animator.has_task:
            self._start_search()
        self.animator.step_once()

    def _step(self) -> bool:
        try:
            event = next(self.gen)
        except StopIteration:
            return False
        self._apply_event(event)
        return True

    def _apply_event(self, event, draw: bool = True) -> None:
        kind = event[0]
        if kind in ("frontier", "visit", "path"):
            cell = event[1]
            if kind == "frontier" and self.visual.get(cell) == "visited":
                return
            self.visual[cell] = {"frontier": "frontier", "visit": "visited", "path": "path"}[kind]
            if kind == "visit":
                self.stats["visited"] += 1
                if draw:
                    self._set_current(cell)
                else:
                    self.current = cell
            if draw:
                self.paint(cell)
                self._update_stats()
        elif kind == "done":
            self.stats["steps"], self.stats["cost"] = event[1], event[2]
            self.current = None
        elif kind == "no_path":
            self.current = None
        elif kind == "reset":
            self.repaint_all()
        elif kind == "carve":
            self.paint(event[1])
        elif kind == "current":
            self._set_current(event[1])

    def _on_finish(self) -> None:
        if self.mode == "maze":
            self.mode = None
            self._set_current(None)
            self.repaint_all()
            self.status.set("Maze ready! Every cell is reachable by exactly one route. Press Play to solve it.")
            return
        self.mode = None
        self.live = True
        self._set_current(None)
        self.repaint_all()
        s = self.stats
        if s["steps"] is None:
            self.status.set(f"✘ No path! {self.algo.get()} explored {s['visited']} cells. "
                            "Live mode on: edit the board to try again.")
        else:
            self.status.set(f"✔ {self.algo.get()}: path of {s['steps']} moves, cost {s['cost']}, "
                            f"{s['visited']} cells explored. Live mode: drag start/goal or draw to re-solve!")

    def solve_instantly(self) -> None:
        """Run the whole search without animation (used by live mode)."""
        self.animator.set_task(None)
        self.visual.clear()
        self.current = None
        self.stats = {"visited": 0, "steps": None, "cost": None}
        for event in PATH_ALGORITHMS[self.algo.get()].func(self.grid, self.start, self.goal):
            self._apply_event(event, draw=False)
        self.current = None
        self.live = True
        self.repaint_all()
        s = self.stats
        if s["steps"] is None:
            self.status.set(f"Live: no path - {s['visited']} cells explored.")
        else:
            self.status.set(f"Live: {self.algo.get()} found {s['steps']} moves (cost {s['cost']}), "
                            f"exploring {s['visited']} cells.")

    def compare_all(self) -> None:
        results = {name: run_pathfinding(alg.func, self.grid, self.start, self.goal)
                   for name, alg in PATH_ALGORITHMS.items()}
        best = min((r["cost"] for r in results.values() if r["cost"] is not None), default=None)
        rows = []
        for name, r in results.items():
            if r["steps"] is None:
                rows.append((name, r["visited"], "no path", "-", "-"))
            else:
                rows.append((name, r["visited"], r["steps"], r["cost"],
                             "✔ cheapest" if r["cost"] == best else f"+{r['cost'] - best}"))
        show_table(self, "Compare path-finding algorithms on this board",
                   ["Algorithm", "Cells explored", "Path length", "Path cost", "Optimal?"], rows,
                   note=f"Normal cells cost 1, mud costs {WEIGHT_COST}. Fewer explored cells = less work. "
                        "A* should match Dijkstra's cost while exploring fewer cells.")
