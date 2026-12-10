"""Sorting visualizer tab: single run or a head-to-head race of two algorithms."""

import random
import re
import time
import tkinter as tk
from tkinter import messagebox, ttk
from typing import List, Optional

from ..algorithms.sorting import SORTING_ALGORITHMS, count_operations
from .common import PALETTE, Animator, PlaybackControls, legend, show_table

PATTERNS = ["Random", "Nearly sorted", "Reversed", "Few unique"]


def make_data(pattern: str, n: int, rng: random.Random) -> List[int]:
    if pattern == "Few unique":
        return [rng.choice([20, 40, 60, 80, 100]) for _ in range(n)]
    data = [rng.randint(5, 100) for _ in range(n)]
    if pattern == "Reversed":
        data.sort(reverse=True)
    elif pattern == "Nearly sorted":
        data.sort()
        for _ in range(max(1, n // 10)):
            i, j = rng.randrange(n), rng.randrange(n)
            data[i], data[j] = data[j], data[i]
    return data


class SortLane:
    """One animated bar chart running one algorithm."""

    def __init__(self, parent: tk.Misc):
        self.frame = ttk.Frame(parent, style="Card.TFrame", padding=8)
        self.title_var = tk.StringVar()
        self.stats_var = tk.StringVar()
        ttk.Label(self.frame, textvariable=self.title_var, style="CardTitle.TLabel").pack(anchor="w")
        self.canvas = tk.Canvas(self.frame, bg=PALETTE["canvas"], highlightthickness=0, height=150)
        self.canvas.pack(fill="both", expand=True, pady=6)
        ttk.Label(self.frame, textvariable=self.stats_var, style="Card.TLabel").pack(anchor="w")
        self.canvas.bind("<Configure>", lambda _e: self.draw())
        self.data: List[int] = []
        self.name = ""
        self.gen = None
        self.reset_state()

    def reset_state(self) -> None:
        self.highlights = {}
        self.sorted = set()
        self.pivot: Optional[int] = None
        self.range: Optional[tuple] = None
        self.comparisons = self.swaps = self.writes = self.steps = 0
        self.done = False

    def load(self, data: List[int], algo_name: str) -> None:
        self.data = list(data)
        self.name = algo_name
        self.gen = SORTING_ALGORITHMS[algo_name].func(self.data)
        self.reset_state()
        self.title_var.set(f"{algo_name}   ·   {SORTING_ALGORITHMS[algo_name].complexity}")
        self.draw()

    def step(self) -> bool:
        """Advance one event. Returns False when the algorithm is finished."""
        if self.done:
            return False
        self.highlights = {}
        try:
            event = next(self.gen)
        except StopIteration:
            self.done = True
            self.sorted = set(range(len(self.data)))
            self.pivot = self.range = None
            return False
        self.steps += 1
        kind = event[0]
        if kind == "compare":
            self.comparisons += 1
            self.highlights = {event[1]: PALETTE["compare"], event[2]: PALETTE["compare"]}
        elif kind == "swap":
            self.swaps += 1
            i, j = event[1], event[2]
            self.highlights = {i: PALETTE["swap"], j: PALETTE["swap"]}
            # Keep the pivot marker attached to the pivot value when it moves.
            if self.pivot == i:
                self.pivot = j
            elif self.pivot == j:
                self.pivot = i
        elif kind == "set":
            self.writes += 1
            self.highlights = {event[1]: PALETTE["swap"]}
        elif kind == "pivot":
            self.pivot = event[1]
        elif kind == "range":
            self.range = (event[1], event[2])
            self.pivot = None
        elif kind == "sorted":
            self.sorted.add(event[1])
        return True

    def draw(self) -> None:
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 10 or not self.data:
            return
        n = len(self.data)
        top = max(self.data) or 1
        bw = w / n
        gap = 0 if bw < 4 else (1 if n > 60 else 2)
        show_values = n <= 40
        usable = h - (20 if show_values else 6)
        if self.range:
            lo, hi = self.range
            c.create_rectangle(lo * bw, 0, (hi + 1) * bw, h, fill=PALETTE["range"], outline="")
        for i, v in enumerate(self.data):
            colour = self.highlights.get(i)
            if colour is None:
                if i == self.pivot:
                    colour = PALETTE["pivot"]
                elif i in self.sorted:
                    colour = PALETTE["sorted"]
                else:
                    colour = PALETTE["bar"]
            bar_h = max(2, v / top * usable)
            x0 = i * bw + gap / 2
            x1 = max(x0 + 1, (i + 1) * bw - gap / 2)
            c.create_rectangle(x0, h - 2 - bar_h, x1, h - 2, fill=colour, outline="")
            if show_values:
                c.create_text((x0 + x1) / 2, h - 2 - bar_h - 8, text=str(v),
                              font=("Segoe UI", 8), fill=PALETTE["muted"])
        status = "   ✔ DONE" if self.done else ""
        self.stats_var.set(f"Comparisons: {self.comparisons}    Swaps: {self.swaps}    "
                           f"Writes: {self.writes}    Steps: {self.steps}{status}")


class SortingTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=10)
        self.rng = random.Random()
        self.lanes: List[SortLane] = []
        self.finish_order: List[SortLane] = []
        self.animator = Animator(self, self._render, on_state=self._on_state)

        names = list(SORTING_ALGORITHMS)
        self.algo_a = tk.StringVar(value="Quick Sort")
        self.algo_b = tk.StringVar(value="Bubble Sort")
        self.race = tk.BooleanVar(value=False)
        self.pattern = tk.StringVar(value="Random")
        self.size = tk.IntVar(value=40)
        self.status = tk.StringVar()

        # ---- left: controls -------------------------------------------------
        side = ttk.Frame(self, width=290)
        side.pack(side="left", fill="y", padx=(0, 10))

        box = ttk.LabelFrame(side, text="Algorithm", padding=8)
        box.pack(fill="x")
        cb_a = ttk.Combobox(box, textvariable=self.algo_a, values=names, state="readonly")
        cb_a.pack(fill="x")
        cb_a.bind("<<ComboboxSelected>>", lambda _e: self.reset())
        ttk.Checkbutton(box, text="Race mode: compare two algorithms", variable=self.race,
                        command=self._toggle_race).pack(anchor="w", pady=(8, 2))
        self.cb_b = ttk.Combobox(box, textvariable=self.algo_b, values=names, state="disabled")
        self.cb_b.pack(fill="x")
        self.cb_b.bind("<<ComboboxSelected>>", lambda _e: self.reset())

        box = ttk.LabelFrame(side, text="Data", padding=8)
        box.pack(fill="x", pady=8)
        ttk.Label(box, text="Pattern").grid(row=0, column=0, sticky="w")
        cb_p = ttk.Combobox(box, textvariable=self.pattern, values=PATTERNS, state="readonly", width=16)
        cb_p.grid(row=0, column=1, sticky="ew")
        cb_p.bind("<<ComboboxSelected>>", lambda _e: self.new_data())
        self.size_label = ttk.Label(box, text="")
        self.size_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        scale = ttk.Scale(box, from_=5, to=150, orient="horizontal", command=self._on_size)
        scale.set(self.size.get())
        scale.bind("<ButtonRelease-1>", lambda _e: self.new_data())
        scale.grid(row=2, column=0, columnspan=2, sticky="ew")
        ttk.Button(box, text="🎲 New data", command=self.new_data).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Label(box, text="Or type your own numbers:").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(10, 2))
        self.custom = ttk.Entry(box)
        self.custom.insert(0, "38, 27, 43, 3, 9, 82, 10")
        self.custom.grid(row=5, column=0, columnspan=2, sticky="ew")
        self.custom.bind("<Return>", lambda _e: self.use_custom())
        ttk.Button(box, text="Use my numbers", command=self.use_custom).grid(
            row=6, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        box.columnconfigure(1, weight=1)

        self.controls = PlaybackControls(side, self.animator, self.toggle, self.step, self.reset)
        self.controls.pack(fill="x")

        ttk.Button(side, text="📊 Benchmark all algorithms", command=self.benchmark).pack(
            fill="x", pady=(8, 0))

        # ---- right: visualisation ------------------------------------------
        main = ttk.Frame(self)
        main.pack(side="left", fill="both", expand=True)
        legend(main, [(PALETTE["compare"], "Compare"), (PALETTE["swap"], "Swap / write"),
                      (PALETTE["pivot"], "Pivot / current min"), (PALETTE["sorted"], "Final position"),
                      (PALETTE["range"], "Active range")]).pack(fill="x", pady=(0, 6))
        self.lanes_frame = ttk.Frame(main)
        self.lanes_frame.pack(fill="both", expand=True)
        info = ttk.Frame(main, style="Card.TFrame", padding=10)
        info.pack(fill="x", pady=(8, 0))
        self.info_label = ttk.Label(info, text="", style="Card.TLabel", justify="left", wraplength=850)
        self.info_label.pack(anchor="w")
        ttk.Label(main, textvariable=self.status, style="Status.TLabel").pack(anchor="w", pady=(6, 0))

        self._on_size(self.size.get())
        self._build_lanes()
        self.new_data()

    # ---- setup helpers -----------------------------------------------------
    def _on_size(self, value) -> None:
        self.size.set(int(float(value)))
        self.size_label.config(text=f"Size: {self.size.get()} values")

    def _toggle_race(self) -> None:
        self.cb_b.config(state="readonly" if self.race.get() else "disabled")
        self._build_lanes()
        self.reset()

    def _build_lanes(self) -> None:
        for lane in self.lanes:
            lane.frame.destroy()
        count = 2 if self.race.get() else 1
        self.lanes = [SortLane(self.lanes_frame) for _ in range(count)]
        for lane in self.lanes:
            lane.frame.pack(fill="both", expand=True, pady=3)

    def _selected_algorithms(self) -> List[str]:
        return [self.algo_a.get(), self.algo_b.get()][:len(self.lanes)]

    # ---- actions -----------------------------------------------------------
    def new_data(self) -> None:
        self.base_data = make_data(self.pattern.get(), self.size.get(), self.rng)
        self.data_source = f"pattern: {self.pattern.get()}"
        self.reset()

    def use_custom(self) -> None:
        parts = [p for p in re.split(r"[,\s]+", self.custom.get().strip()) if p]
        try:
            values = [int(p) for p in parts]
        except ValueError:
            messagebox.showerror("Invalid input", "Please enter whole numbers separated by commas.")
            return
        if not 2 <= len(values) <= 150 or any(v < 1 or v > 999 for v in values):
            messagebox.showerror("Invalid input", "Enter between 2 and 150 numbers, each from 1 to 999.")
            return
        self.base_data = values
        self.data_source = "your own numbers"
        self.reset()

    def reset(self) -> None:
        self.finish_order = []
        for lane, name in zip(self.lanes, self._selected_algorithms()):
            lane.load(self.base_data, name)
        self.animator.set_task(self._step, on_finish=self._on_finish)
        infos = [SORTING_ALGORITHMS[name] for name in dict.fromkeys(self._selected_algorithms())]
        self.info_label.config(text="\n".join(f"{a.name}: {a.description}" for a in infos))
        self.status.set(f"Ready - {len(self.base_data)} values. Press Play or Step.")

    def toggle(self) -> None:
        if not self.animator.has_task:
            self.reset()
        self.animator.toggle()

    def step(self) -> None:
        if not self.animator.has_task:
            self.reset()
        self.animator.step_once()

    def _step(self) -> bool:
        alive = [lane.step() for lane in self.lanes]  # list, not any(): step every lane
        for lane in self.lanes:
            if lane.done and lane not in self.finish_order:
                self.finish_order.append(lane)
                if len(self.lanes) == 2 and len(self.finish_order) == 1:
                    self.status.set(f"🏁 {lane.name} finished first after {lane.steps} steps!")
        return any(alive)

    def _on_finish(self) -> None:
        if len(self.lanes) == 2:
            a, b = self.finish_order
            if a.steps == b.steps:
                self.status.set(f"🏁 It's a tie - both took {a.steps} steps.")
            else:
                self.status.set(f"🏆 {a.name} wins: {a.steps} steps vs {b.steps} for {b.name} "
                                f"({b.steps / max(1, a.steps):.1f}× more work).")
        else:
            lane = self.lanes[0]
            self.status.set(f"✔ Sorted {len(lane.data)} values with {lane.name}: "
                            f"{lane.comparisons} comparisons, {lane.swaps} swaps, {lane.writes} writes.")

    def _render(self) -> None:
        for lane in self.lanes:
            lane.draw()

    def _on_state(self) -> None:
        self.controls.refresh()

    def benchmark(self) -> None:
        rows = []
        for name, alg in SORTING_ALGORITHMS.items():
            data = list(self.base_data)
            t0 = time.perf_counter()
            counts = count_operations(alg.func, data)
            ms = (time.perf_counter() - t0) * 1000
            ok = "✔" if data == sorted(self.base_data) else "✘"
            rows.append((name, counts["compare"], counts["swap"], counts["set"],
                         counts["steps"], f"{ms:.2f}", ok))
        rows.sort(key=lambda r: r[4])
        show_table(self, "Benchmark - all sorting algorithms",
                   ["Algorithm", "Comparisons", "Swaps", "Writes", "Total steps", "Time (ms)", "Correct"],
                   rows,
                   note=f"Measured on the current data set (n = {len(self.base_data)}, "
                        f"{self.data_source}). Sorted by total steps - the same measure used by race mode. "
                        "Try 'Reversed' or 'Nearly sorted' data and see how the ranking changes!")
