"""Main application window: a header plus one notebook tab per simulator."""

import sys
import tkinter as tk
from tkinter import ttk

from .common import PALETTE
from .pathfinding_tab import PathfindingTab
from .searching_tab import SearchingTab
from .sorting_tab import SortingTab


def _enable_high_dpi() -> None:
    """Crisp text on Windows high-DPI screens (no-op elsewhere)."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


class AlgoLabApp(tk.Tk):
    def __init__(self):
        _enable_high_dpi()
        super().__init__()
        self.title("AlgoLab - Interactive Algorithm Simulator")
        self.scale = max(1.0, self.winfo_fpixels("1i") / 96)  # 1.0 at 100% Windows scaling
        width, height = int(1320 * self.scale), int(820 * self.scale)
        self.geometry(f"{min(width, self.winfo_screenwidth() - 40)}x"
                      f"{min(height, self.winfo_screenheight() - 80)}")
        self.minsize(int(1100 * self.scale), int(700 * self.scale))
        self.configure(bg=PALETTE["bg"])
        self._style()

        header = ttk.Frame(self, style="Header.TFrame", padding=(16, 10))
        header.pack(fill="x")
        ttk.Label(header, text="AlgoLab", style="HeaderTitle.TLabel").pack(side="left")
        ttk.Label(header, text="   watch algorithms think, one step at a time",
                  style="HeaderSub.TLabel").pack(side="left", pady=(6, 0))

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        self.tabs = [
            (SortingTab(self.notebook), "  📶 Sorting  "),
            (SearchingTab(self.notebook), "  🔍 Searching  "),
            (PathfindingTab(self.notebook, cell_size=int(20 * self.scale)), "  🧭 Path-finding  "),
        ]
        for tab, label in self.tabs:
            self.notebook.add(tab, text=label)

        # Keyboard shortcuts act on whichever tab is visible.
        self.bind_all("<space>", lambda e: self._shortcut(e, "toggle"))
        self.bind_all("<Right>", lambda e: self._shortcut(e, "step"))
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)

    def _current_tab(self):
        return self.nametowidget(self.notebook.select())

    def _shortcut(self, event, action: str):
        if isinstance(event.widget, (tk.Entry, ttk.Entry, tk.Text, ttk.Combobox)):
            return None  # let the user type normally
        getattr(self._current_tab(), action)()
        return "break"

    def _on_tab_change(self, _event=None) -> None:
        # Pause animations on tabs that are no longer visible.
        current = self._current_tab()
        for tab, _ in self.tabs:
            if tab is not current:
                tab.animator.pause()

    def _style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        base = ("Segoe UI", 10)
        style.configure(".", background=PALETTE["bg"], foreground=PALETTE["text"], font=base)
        style.configure("TFrame", background=PALETTE["bg"])
        style.configure("TLabelframe", background=PALETTE["bg"])
        style.configure("TLabelframe.Label", background=PALETTE["bg"], foreground=PALETTE["accent"],
                        font=("Segoe UI", 10, "bold"))
        style.configure("Card.TFrame", background=PALETTE["card"])
        style.configure("Card.TLabel", background=PALETTE["card"])
        style.configure("CardTitle.TLabel", background=PALETTE["card"], font=("Segoe UI", 10, "bold"))
        style.configure("Muted.TLabel", foreground=PALETTE["muted"], font=("Segoe UI", 9))
        style.configure("Status.TLabel", foreground=PALETTE["accent"], font=("Segoe UI", 11, "bold"))
        style.configure("Title.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("Header.TFrame", background=PALETTE["accent"])
        style.configure("HeaderTitle.TLabel", background=PALETTE["accent"], foreground="white",
                        font=("Segoe UI", 18, "bold"))
        style.configure("HeaderSub.TLabel", background=PALETTE["accent"], foreground="#c7d2fe",
                        font=("Segoe UI", 11))
        style.configure("TNotebook", background=PALETTE["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", padding=(12, 6), font=("Segoe UI", 11))
        style.map("TNotebook.Tab", background=[("selected", PALETTE["card"])],
                  foreground=[("selected", PALETTE["accent"])])
        style.configure("Accent.TButton", background=PALETTE["accent"], foreground="white",
                        font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#4338ca")])
        style.configure("TButton", padding=(8, 4))
        style.configure("Treeview", rowheight=int(24 * self.scale), font=base)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))


def main() -> None:
    app = AlgoLabApp()
    app.mainloop()


if __name__ == "__main__":
    main()
