"""Searching visualizer tab with a step-by-step explanation log."""

import random
import tkinter as tk
from tkinter import messagebox, ttk
from typing import List, Optional

from ..algorithms.searching import SEARCH_ALGORITHMS, run_search
from .common import PALETTE, Animator, PlaybackControls, legend, show_table


class SearchingTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=10)
        self.rng = random.Random()
        self.animator = Animator(self, self._render, on_state=lambda: self.controls.refresh())
        self.algo = tk.StringVar(value="Binary Search")
        self.size = tk.IntVar(value=30)
        self.target_var = tk.StringVar()
        self.status = tk.StringVar()
        self.data: List[int] = []
        self.target = 0

        # ---- left: controls -------------------------------------------------
        side = ttk.Frame(self, width=290)
        side.pack(side="left", fill="y", padx=(0, 10))

        box = ttk.LabelFrame(side, text="Algorithm", padding=8)
        box.pack(fill="x")
        cb = ttk.Combobox(box, textvariable=self.algo, values=list(SEARCH_ALGORITHMS), state="readonly")
        cb.pack(fill="x")
        cb.bind("<<ComboboxSelected>>", lambda _e: self.reset())

        box = ttk.LabelFrame(side, text="Sorted list", padding=8)
        box.pack(fill="x", pady=8)
        self.size_label = ttk.Label(box)
        self.size_label.pack(anchor="w")
        scale = ttk.Scale(box, from_=8, to=80, orient="horizontal", command=self._on_size)
        scale.set(self.size.get())
        scale.bind("<ButtonRelease-1>", lambda _e: self.new_list())
        scale.pack(fill="x")
        ttk.Button(box, text="🎲 New list", command=self.new_list).pack(fill="x", pady=(6, 0))

        box = ttk.LabelFrame(side, text="Target", padding=8)
        box.pack(fill="x")
        row = ttk.Frame(box)
        row.pack(fill="x")
        entry = ttk.Entry(row, textvariable=self.target_var, width=8)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda _e: self.set_target_from_entry())
        ttk.Button(row, text="Set", command=self.set_target_from_entry).pack(side="left", padx=(4, 0))
        ttk.Button(box, text="Random value in the list",
                   command=lambda: self.random_target(True)).pack(fill="x", pady=(6, 2))
        ttk.Button(box, text="Random value NOT in the list",
                   command=lambda: self.random_target(False)).pack(fill="x")
        ttk.Label(box, text="Tip: click any bar to search for it.", style="Muted.TLabel").pack(
            anchor="w", pady=(6, 0))

        self.controls = PlaybackControls(side, self.animator, self.toggle, self.step, self.reset)
        self.controls.pack(fill="x", pady=8)
        ttk.Button(side, text="📊 Compare all algorithms", command=self.compare_all).pack(fill="x")

        # ---- right: visualisation ------------------------------------------
        main = ttk.Frame(self)
        main.pack(side="left", fill="both", expand=True)
        legend(main, [(PALETTE["compare"], "Checking now"), (PALETTE["checked"], "Already checked"),
                      (PALETTE["eliminated"], "Ruled out"), (PALETTE["sorted"], "Found"),
                      (PALETTE["target"], "Target line")]).pack(fill="x", pady=(0, 6))
        card = ttk.Frame(main, style="Card.TFrame", padding=8)
        card.pack(fill="both", expand=True)
        self.title = ttk.Label(card, style="CardTitle.TLabel")
        self.title.pack(anchor="w")
        self.canvas = tk.Canvas(card, bg=PALETTE["canvas"], highlightthickness=0, height=260)
        self.canvas.pack(fill="both", expand=True, pady=6)
        self.canvas.bind("<Configure>", lambda _e: self._render())
        self.canvas.bind("<Button-1>", self._on_click)
        self.stats = ttk.Label(card, style="Card.TLabel")
        self.stats.pack(anchor="w")

        log_card = ttk.Frame(main, style="Card.TFrame", padding=8)
        log_card.pack(fill="both", pady=(8, 0))
        ttk.Label(log_card, text="What the algorithm is thinking", style="CardTitle.TLabel").pack(anchor="w")
        self.log = tk.Text(log_card, height=9, relief="flat", bg=PALETTE["canvas"],
                           font=("Consolas", 10), wrap="word", state="disabled")
        self.log.pack(fill="both", expand=True, pady=(4, 0))
        ttk.Label(main, textvariable=self.status, style="Status.TLabel").pack(anchor="w", pady=(6, 0))

        self._on_size(self.size.get())
        self.new_list()

    # ---- data ----------------------------------------------------------------
    def _on_size(self, value) -> None:
        self.size.set(int(float(value)))
        self.size_label.config(text=f"Size: {self.size.get()} values")

    def new_list(self) -> None:
        n = self.size.get()
        self.data = sorted(self.rng.sample(range(1, n * 4), n))
        self.random_target(True)

    def random_target(self, present: bool) -> None:
        if present:
            self.target = self.rng.choice(self.data)
        else:
            present_values = set(self.data)
            missing = [v for v in range(1, max(self.data) + 10) if v not in present_values]
            self.target = self.rng.choice(missing)
        self.target_var.set(str(self.target))
        self.reset()

    def set_target_from_entry(self) -> None:
        try:
            self.target = int(self.target_var.get())
        except ValueError:
            messagebox.showerror("Invalid target", "The target must be a whole number.")
            return
        self.reset()

    def _on_click(self, event) -> None:
        if not self.data or self.canvas.winfo_width() < 10:
            return
        i = int(event.x / (self.canvas.winfo_width() / len(self.data)))
        if 0 <= i < len(self.data):
            self.target = self.data[i]
            self.target_var.set(str(self.target))
            self.reset()

    # ---- animation -----------------------------------------------------------
    def reset(self) -> None:
        alg = SEARCH_ALGORITHMS[self.algo.get()]
        self.gen = alg.func(self.data, self.target)
        self.current: Optional[int] = None
        self.checked = set()
        self.window: Optional[tuple] = None
        self.found: Optional[int] = None
        self.not_found = False
        self.checks = 0
        self.log_lines = 0
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.title.config(text=f"{alg.name}  ·  {alg.complexity}  ·  {alg.description}",
                          wraplength=850)
        self.animator.set_task(self._step, on_finish=self._on_finish)
        self.status.set(f"Searching for {self.target} in {len(self.data)} sorted values. Press Play or Step.")
        self._render()

    def toggle(self) -> None:
        if not self.animator.has_task:
            self.reset()
        self.animator.toggle()

    def step(self) -> None:
        if not self.animator.has_task:
            self.reset()
        self.animator.step_once()

    def _step(self) -> bool:
        try:
            event = next(self.gen)
        except StopIteration:
            return False
        kind = event[0]
        if kind == "check":
            if self.current is not None:
                self.checked.add(self.current)
            self.current = event[1]
            self.checks += 1
        elif kind == "range":
            self.window = (event[1], event[2])
        elif kind == "found":
            self.found = event[1]
        elif kind == "not_found":
            self.not_found = True
            if self.current is not None:
                self.checked.add(self.current)
            self.current = None
        self._log(event[-1])
        return True

    def _log(self, message: str) -> None:
        self.log_lines += 1
        self.log.config(state="normal")
        self.log.insert("end", f"{self.log_lines:>3}. {message}\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def _on_finish(self) -> None:
        if self.found is not None:
            self.status.set(f"✔ Found {self.target} at index {self.found} after {self.checks} checks "
                            f"(a linear scan would need {self.found + 1}).")
        else:
            self.status.set(f"✘ {self.target} is not in the list - confirmed after {self.checks} checks.")

    def _render(self) -> None:
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 10 or not self.data:
            return
        n = len(self.data)
        top = max(max(self.data), self.target, 1)
        bw = w / n
        gap = 1 if n > 50 else 3
        show_text = n <= 40
        bottom = h - (18 if show_text else 4)
        usable = bottom - 22
        for i, v in enumerate(self.data):
            if i == self.found:
                colour = PALETTE["sorted"]
            elif i == self.current:
                colour = PALETTE["compare"]
            elif i in self.checked:
                colour = PALETTE["checked"]
            elif self.window and not (self.window[0] <= i <= self.window[1]):
                colour = PALETTE["eliminated"]
            elif self.not_found:
                colour = PALETTE["eliminated"]
            else:
                colour = PALETTE["bar"]
            bar_h = max(3, v / top * usable)
            x0, x1 = i * bw + gap / 2, max(i * bw + gap / 2 + 1, (i + 1) * bw - gap / 2)
            c.create_rectangle(x0, bottom - bar_h, x1, bottom, fill=colour, outline="")
            if show_text:
                c.create_text((x0 + x1) / 2, bottom - bar_h - 8, text=str(v),
                              font=("Segoe UI", 8), fill=PALETTE["text"])
                c.create_text((x0 + x1) / 2, bottom + 9, text=str(i),
                              font=("Segoe UI", 7), fill=PALETTE["muted"])
        if self.window and not self.not_found and self.found is None:
            lo, hi = self.window
            c.create_rectangle(lo * bw, 2, (hi + 1) * bw, bottom, outline=PALETTE["accent"], dash=(3, 3))
        y = bottom - self.target / top * usable
        c.create_line(0, y, w, y, fill=PALETTE["target"], dash=(6, 4), width=2)
        c.create_text(w - 6, y - 9, text=f"target = {self.target}", anchor="e",
                      fill=PALETTE["target"], font=("Segoe UI", 9, "bold"))
        self.stats.config(text=f"Checks (comparisons): {self.checks}    List size: {n}")

    def compare_all(self) -> None:
        rows = []
        for name, alg in SEARCH_ALGORITHMS.items():
            index, checks = run_search(alg.func, self.data, self.target)
            average = sum(run_search(alg.func, self.data, v)[1] for v in self.data) / len(self.data)
            worst = max(run_search(alg.func, self.data, v)[1] for v in self.data)
            rows.append((name, checks, "not found" if index is None else index,
                         f"{average:.1f}", worst, alg.complexity))
        show_table(self, f"Compare search algorithms (target = {self.target})",
                   ["Algorithm", "Checks", "Result index", "Avg checks", "Worst checks", "Big-O"],
                   rows,
                   note="'Avg' and 'Worst' are measured by searching for every value in the current "
                        f"list (n = {len(self.data)}). Make the list bigger to watch the gap between "
                        "O(n) and O(log n) grow.")
