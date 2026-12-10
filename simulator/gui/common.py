"""Shared GUI pieces: colours, the animation engine and reusable widgets."""

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk
from typing import Callable, Iterable, List, Optional, Sequence

PALETTE = {
    "bg": "#eef1f6",
    "card": "#ffffff",
    "canvas": "#fbfcfe",
    "text": "#1f2937",
    "muted": "#6b7280",
    "accent": "#4f46e5",
    # bars
    "bar": "#60a5fa",
    "compare": "#f59e0b",
    "swap": "#ef4444",
    "pivot": "#a855f7",
    "sorted": "#22c55e",
    "range": "#e0e7ff",
    "eliminated": "#d1d5db",
    "checked": "#fcd34d",
    "target": "#dc2626",
    # grid
    "empty": "#ffffff",
    "gridline": "#e5e7eb",
    "wall": "#1f2937",
    "weight": "#b7926b",
    "start": "#10b981",
    "goal": "#ef4444",
    "frontier": "#a5f3fc",
    "frontier_w": "#7fb8a8",
    "visited": "#93c5fd",
    "visited_w": "#8b7fc7",
    "current": "#f472b6",
    "path": "#facc15",
}

# speed level -> (delay between ticks in ms, events processed per tick)
SPEEDS = {
    1: (600, 1), 2: (350, 1), 3: (200, 1), 4: (110, 1), 5: (60, 1),
    6: (30, 1), 7: (12, 1), 8: (1, 2), 9: (1, 6), 10: (1, 25),
}


class Animator:
    """Drives a step function with ``after()`` so the GUI never freezes.

    ``step_fn`` performs one event and returns False once the task is finished.
    ``render_fn`` is called after every batch of steps to redraw the screen.
    """

    def __init__(self, widget: tk.Misc, render_fn: Callable[[], None],
                 on_state: Optional[Callable[[], None]] = None):
        self.widget = widget
        self.render_fn = render_fn
        self.on_state = on_state
        self.speed = 6
        self.running = False
        self.finished = False
        self.step_fn: Optional[Callable[[], bool]] = None
        self.on_finish: Optional[Callable[[], None]] = None
        self._job = None

    @property
    def has_task(self) -> bool:
        return self.step_fn is not None and not self.finished

    def set_task(self, step_fn: Optional[Callable[[], bool]],
                 on_finish: Optional[Callable[[], None]] = None) -> None:
        self.pause()
        self.step_fn = step_fn
        self.on_finish = on_finish
        self.finished = False
        self._notify()

    def play(self) -> None:
        if self.running or not self.has_task:
            return
        self.running = True
        self._notify()
        self._tick()

    def pause(self) -> None:
        self.running = False
        if self._job is not None:
            self.widget.after_cancel(self._job)
            self._job = None
        self._notify()

    def toggle(self) -> None:
        if self.running:
            self.pause()
        else:
            self.play()

    def step_once(self) -> None:
        self.pause()
        if not self.has_task:
            return
        alive = self.step_fn()
        self.render_fn()
        if not alive:
            self._finish()

    def _tick(self) -> None:
        self._job = None
        if not self.running:
            return
        delay, batch = SPEEDS[self.speed]
        for _ in range(batch):
            if not self.step_fn():
                self.render_fn()
                self._finish()
                return
        self.render_fn()
        self._job = self.widget.after(delay, self._tick)

    def _finish(self) -> None:
        self.running = False
        self.finished = True
        self._notify()
        if self.on_finish:
            self.on_finish()

    def _notify(self) -> None:
        if self.on_state:
            self.on_state()


class PlaybackControls(ttk.LabelFrame):
    """Play/Pause, Step, Reset buttons and a speed slider."""

    def __init__(self, parent, animator: Animator, on_play: Callable[[], None],
                 on_step: Callable[[], None], on_reset: Callable[[], None],
                 reset_label: str = "Reset"):
        super().__init__(parent, text="Playback", padding=8)
        self.animator = animator
        self.play_btn = ttk.Button(self, text="▶ Play", style="Accent.TButton", command=on_play)
        self.play_btn.grid(row=0, column=0, sticky="ew", padx=2)
        ttk.Button(self, text="Step ⏭", command=on_step).grid(row=0, column=1, sticky="ew", padx=2)
        ttk.Button(self, text=reset_label, command=on_reset).grid(row=0, column=2, sticky="ew", padx=2)
        self.columnconfigure((0, 1, 2), weight=1)

        self.speed_var = tk.IntVar(value=animator.speed)
        self.speed_label = ttk.Label(self, text="")
        self.speed_label.grid(row=1, column=0, columnspan=3, sticky="w", pady=(8, 0))
        scale = ttk.Scale(self, from_=1, to=10, orient="horizontal",
                          command=self._on_speed)
        scale.set(animator.speed)
        scale.grid(row=2, column=0, columnspan=3, sticky="ew")
        self._on_speed(animator.speed)
        ttk.Label(self, text="Space = play/pause   → = step", style="Muted.TLabel").grid(
            row=3, column=0, columnspan=3, sticky="w", pady=(6, 0))

    def _on_speed(self, value) -> None:
        level = int(round(float(value)))
        self.animator.speed = level
        self.speed_label.config(text=f"Speed: {level}/10")

    def refresh(self) -> None:
        self.play_btn.config(text="⏸ Pause" if self.animator.running else "▶ Play")


def show_table(parent: tk.Misc, title: str, columns: Sequence[str],
               rows: Iterable[Sequence], note: str = "") -> None:
    """Pop up a small window with a results table."""
    rows = list(rows)
    win = tk.Toplevel(parent)
    win.title(title)
    win.transient(parent.winfo_toplevel())
    win.configure(bg=PALETTE["bg"])
    frame = ttk.Frame(win, padding=12)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text=title, style="Title.TLabel").pack(anchor="w", pady=(0, 8))
    tree = ttk.Treeview(frame, columns=list(columns), show="headings", height=max(3, len(rows)))
    font = tkfont.nametofont("TkDefaultFont")
    for i, col in enumerate(columns):
        cells = [str(col)] + [str(row[i]) for row in rows]
        width = max(font.measure(text) for text in cells) + 30
        tree.heading(col, text=col)
        tree.column(col, anchor="w" if i == 0 else "center", width=width, minwidth=width)
    for row in rows:
        tree.insert("", "end", values=list(row))
    tree.pack(fill="both", expand=True)
    if note:
        ttk.Label(frame, text=note, wraplength=640, style="Muted.TLabel",
                  justify="left").pack(anchor="w", pady=(8, 0))
    ttk.Button(frame, text="Close", command=win.destroy).pack(anchor="e", pady=(10, 0))
    win.focus_set()


def legend(parent: tk.Misc, items: List[tuple]) -> ttk.Frame:
    """A row of coloured squares with labels: items = [(colour, text), ...]."""
    frame = ttk.Frame(parent, style="Card.TFrame")
    for colour, text in items:
        swatch = tk.Canvas(frame, width=12, height=12, highlightthickness=0, bg=PALETTE["card"])
        swatch.create_rectangle(1, 1, 11, 11, fill=colour, outline="#9ca3af")
        swatch.pack(side="left", padx=(8, 3))
        ttk.Label(frame, text=text, style="Card.TLabel").pack(side="left")
    return frame
