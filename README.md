# AlgoLab: Interactive Algorithm Simulator

> 🎬 **Demo video (69 s, with captions):** https://www.youtube.com/watch?v=nL8fPQqSQ-A
> (Backup copy in this repository: [docs/demo.mp4](docs/demo.mp4))

[![AlgoLab demo video - click to watch on YouTube](https://img.youtube.com/vi/nL8fPQqSQ-A/hqdefault.jpg)](https://www.youtube.com/watch?v=nL8fPQqSQ-A)

AlgoLab is a desktop app for watching algorithms work **one step at a time**.
It has three simulators:

| Tab | What you can explore |
|-----|----------------------|
| 📶 **Sorting** | 7 sorting algorithms, a **race mode** that runs two algorithms on the same data, custom input, and a benchmark table |
| 🔍 **Searching** | Linear, Binary, Jump and Interpolation search, with a log that explains each decision in plain English |
| 🧭 **Path-finding** | Draw walls and "mud" on a grid, generate a maze using **backtracking**, and compare BFS, DFS, Dijkstra, A* and Greedy search |

The app is built with **Python + Tkinter only**, so there is nothing to install beyond Python.

![Sorting race](docs/sorting.png)

---

## ✨ Features

### Sorting
- **7 algorithms:** Bubble, Selection, Insertion, Shell, Merge, Quick and Heap sort.
- **Color-coded animation:** compares (orange), swaps/writes (red), pivot or current minimum (purple), final positions (green), and a shaded band for the sub-array being worked on (merge/quick sort).
- **Race mode 🏁:** two algorithms run side by side on identical data, and the app announces the winner and how much more work the loser did.
- **4 data patterns:** Random, Nearly sorted, Reversed, Few unique. These show best and worst cases (for example, Insertion sort on nearly sorted data, or Quick sort on reversed data).
- **Your own numbers:** type a list such as `38, 27, 43, 3, 9` and watch it get sorted.
- **Benchmark all:** a table of comparisons, swaps, writes, total steps, time and a correctness check for every algorithm on the current data.
- Live counters, Big-O complexity, stability info and a plain-language description of each algorithm.

### Searching
- **4 algorithms:** Linear O(n), Binary O(log n), Jump O(√n), Interpolation O(log log n).
- A **"What the algorithm is thinking"** log, e.g. *"Middle index 14 holds 58 > 5: discard the right half."*
- Ruled-out elements turn grey, the search window has a dashed outline, and a red **target line** shows the value being searched for.
- **Click any bar** to search for it, or pick a random value that is (or is not) in the list.
- **Compare all:** checks for the current target, plus the *average and worst-case* number of checks across every value in the list.

### Path-finding
- **Draw on the grid:** walls, mud (costs 5 to cross) and an eraser, with click-and-drag. Right-click erases. Drag the start or goal to move it.
- **5 algorithms:** BFS, DFS, Dijkstra, A*, Greedy best-first. You can see the frontier, visited cells, the current cell and the final path.
- **Maze generator:** carves a perfect maze with recursive backtracking (the same idea as the N-Queens solver from class), animated step by step.
- **Live mode ⚡:** after a search finishes, every edit (drawing a wall, dragging the start or goal) re-solves the path instantly.
- **Compare all:** cells explored, path length and path cost for every algorithm, with the optimal (cheapest) one marked.

### General
- Play / Pause / Step / Reset controls with a **10-level speed slider**.
- Keyboard shortcuts: **Space** = play/pause, **→** = step.
- Animations run on Tkinter's `after()` loop, so the window never freezes.
- Supports high-DPI Windows screens.

| Searching | Path-finding |
|-----------|--------------|
| ![Searching](docs/searching.png) | ![Path-finding](docs/pathfinding.png) |

---

## 🚀 Installation & Running

**Requirements:** Python 3.8 or newer with Tkinter. Tkinter is included with the standard Python installers for Windows and macOS.
There are **no third-party packages**.

```bash
# 1. Get the code
git clone https://github.com/ColumbinaSnowy/algolab.git
cd algolab

# 2. Run the app
python main.py          # on macOS/Linux you may need: python3 main.py
```

> **Linux note:** if you see `ModuleNotFoundError: No module named 'tkinter'`, install it with
> `sudo apt install python3-tk` (Debian/Ubuntu) or `sudo dnf install python3-tkinter` (Fedora).

### Running the tests

```bash
python -m unittest -v
```

The tests check that every sorting algorithm sorts correctly (including edge cases),
that every search finds every value and rejects missing ones, that Dijkstra and A* always
agree on the cheapest cost, and that generated mazes are fully connected trees.

---

## 🕹️ How to use

1. **Sorting tab:** choose an algorithm and a data pattern, then press **▶ Play**, or press **Step** to go one move at a time.
   Tick **Race mode** and choose a second algorithm to race them. Click **Benchmark** to compare all 7.
2. **Searching tab:** click a bar (or use the *Random value* buttons) to choose a target, then press Play and read the log underneath.
3. **Path-finding tab:** click **Generate maze** or **Random walls & mud**, choose an algorithm and press Play.
   When it finishes, drag the green start or red goal around and watch the path update live.

---

## 🧱 Project structure

```
main.py                         # entry point
simulator/
  algorithms/                   # pure Python, no GUI code: easy to test
    sorting.py                  # 7 sorting generators + metadata + operation counter
    searching.py                # 4 search generators with explanation messages
    pathfinding.py              # Grid class, 5 path-finders, maze generator
  gui/
    app.py                      # main window, styling, keyboard shortcuts
    common.py                   # Animator engine, playback controls, tables, legends
    sorting_tab.py
    searching_tab.py
    pathfinding_tab.py
tests/test_algorithms.py        # unit tests for all algorithms
docs/                           # screenshots used in this README
```

### Key design idea: algorithms as generators

Every algorithm is a Python **generator** that `yield`s small events such as
`("compare", i, j)`, `("swap", i, j)` or `("visit", cell)` while it runs:

```python
def bubble_sort(a):
    for i in range(len(a) - 1):
        for j in range(len(a) - 1 - i):
            yield ("compare", j, j + 1)
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                yield ("swap", j, j + 1)
```

This keeps the **algorithm code clean and close to the textbook version**, while the GUI decides what to do with each event:
- the **animator** calls `next()` once per frame to draw it,
- **Step** calls `next()` exactly once,
- **Benchmark**, **Compare all** and **live mode** run the same generator to the end without drawing.

One implementation of each algorithm supports all of these features.

**Python concepts used:** functions, generators (`yield` / `yield from`), recursion, loops,
conditionals, lists, dicts, sets, tuples, `deque` (BFS queue), `heapq` (priority queue for
Dijkstra/A*), dataclasses, classes and inheritance (Tkinter widgets), callbacks/lambdas, and unit tests.

---

## 📚 Lessons Learned

- **Generators are a natural fit for step-by-step simulation.** At first I thought about
  recording every step into a big list. Using `yield` let me pause an algorithm anywhere and resume it later,
  which made Step, Play and instant benchmarks share the same code.
- **Never block the GUI thread.** A `time.sleep()` inside a loop freezes Tkinter. Scheduling work with
  `after()` and processing a *batch* of events per tick gave smooth animation at every speed.
- **Separate logic from presentation.** Keeping the `algorithms/` package free of GUI code meant
  I could write unit tests for it, and the tests caught bugs before I ever saw them on screen.
- **Big-O becomes real when you see it.** Watching Bubble sort take 3× the steps of Quick sort, or
  Binary search finish in 6 checks where Linear search needs 60, taught me more than the formulas did.
- **Choosing the right data structure matters:** a queue gives BFS, a stack gives DFS, and a priority
  queue gives Dijkstra/A*. The search loop is almost the same; only the data structure changes.
- **High-DPI screens and fonts** need to be handled explicitly in Tkinter for the app to look sharp on modern laptops.

## 🔭 Opportunities (future work)

- Add more algorithms: Radix/Counting sort, Tim sort, bidirectional search, and diagonal movement on the grid.
- **Sound effects:** play a tone whose pitch depends on the bar height (popular in sorting visualizers).
- Show a side-by-side pseudocode panel that highlights the line currently executing.
- Plot step counts against input size (n = 10…500) to show the O(n²) vs O(n log n) curves.
- Save and load custom path-finding boards, and export a run as a GIF.
- A web version (e.g. Streamlit or PyScript) so it runs in a browser without installing Python.

## 🏆 Wins

- **Race mode and live path-finding** are my favorite features. They make comparisons between
  algorithms immediate and easy to see.
- One **generator-based architecture** supports animation, stepping, benchmarking and live mode
  for **16 algorithms plus a maze generator**.
- The **maze generator reuses the backtracking idea** from the N-Queens lesson, connecting this project
  to what we learned in class.
- A **unit test suite** that checks correctness (e.g. Dijkstra and A* always agree on the cheapest cost).
- A polished, consistent UI with color legends, explanations and no external dependencies.
