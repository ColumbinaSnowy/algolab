"""Sorting algorithms written as *generators*.

Each algorithm sorts the list it receives **in place** and ``yield``s small
event tuples describing what it just did. The GUI consumes these events one at
a time to animate the algorithm, and the benchmark simply runs them to the end
while counting operations.

Event vocabulary
----------------
("compare", i, j)   two positions are being compared
("swap", i, j)      the values at i and j were just swapped
("set", i)          a value was just written to position i (merge sort)
("pivot", i)        position i holds the current pivot (quick sort)
("range", lo, hi)   the algorithm is now working on the sub-array lo..hi
("sorted", i)       position i holds its final value
"""

from dataclasses import dataclass
from typing import Callable, Dict, Generator, List, Tuple

Event = Tuple
SortGenerator = Generator[Event, None, None]


# --------------------------------------------------------------------------- #
# Simple O(n^2) algorithms
# --------------------------------------------------------------------------- #
def bubble_sort(a: List[int]) -> SortGenerator:
    n = len(a)
    for i in range(n - 1):
        swapped = False
        for j in range(n - 1 - i):
            yield ("compare", j, j + 1)
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                yield ("swap", j, j + 1)
                swapped = True
        yield ("sorted", n - 1 - i)
        if not swapped:  # early exit: already sorted
            break


def selection_sort(a: List[int]) -> SortGenerator:
    n = len(a)
    for i in range(n - 1):
        smallest = i
        yield ("pivot", smallest)
        for j in range(i + 1, n):
            yield ("compare", smallest, j)
            if a[j] < a[smallest]:
                smallest = j
                yield ("pivot", smallest)
        if smallest != i:
            a[i], a[smallest] = a[smallest], a[i]
            yield ("swap", i, smallest)
        yield ("sorted", i)


def insertion_sort(a: List[int]) -> SortGenerator:
    for i in range(1, len(a)):
        j = i
        while j > 0:
            yield ("compare", j - 1, j)
            if a[j - 1] > a[j]:
                a[j - 1], a[j] = a[j], a[j - 1]
                yield ("swap", j - 1, j)
                j -= 1
            else:
                break


def shell_sort(a: List[int]) -> SortGenerator:
    n = len(a)
    gap = n // 2
    while gap > 0:
        for i in range(gap, n):
            j = i
            while j >= gap:
                yield ("compare", j - gap, j)
                if a[j - gap] > a[j]:
                    a[j - gap], a[j] = a[j], a[j - gap]
                    yield ("swap", j - gap, j)
                    j -= gap
                else:
                    break
        gap //= 2


# --------------------------------------------------------------------------- #
# Divide and conquer / O(n log n) algorithms
# --------------------------------------------------------------------------- #
def merge_sort(a: List[int]) -> SortGenerator:
    yield from _merge_sort(a, 0, len(a) - 1)


def _merge_sort(a: List[int], lo: int, hi: int) -> SortGenerator:
    if lo >= hi:
        return
    mid = (lo + hi) // 2
    yield from _merge_sort(a, lo, mid)
    yield from _merge_sort(a, mid + 1, hi)

    yield ("range", lo, hi)
    left, right = a[lo:mid + 1], a[mid + 1:hi + 1]
    i = j = 0
    k = lo
    while i < len(left) and j < len(right):
        yield ("compare", k, mid + 1 + j)
        if left[i] <= right[j]:  # "<=" keeps merge sort stable
            a[k] = left[i]
            i += 1
        else:
            a[k] = right[j]
            j += 1
        yield ("set", k)
        k += 1
    for value in left[i:] + right[j:]:
        a[k] = value
        yield ("set", k)
        k += 1


def quick_sort(a: List[int]) -> SortGenerator:
    yield from _quick_sort(a, 0, len(a) - 1)


def _quick_sort(a: List[int], lo: int, hi: int) -> SortGenerator:
    if lo >= hi:
        if lo == hi:
            yield ("sorted", lo)
        return
    yield ("range", lo, hi)
    pivot = a[hi]  # Lomuto partition: last element is the pivot
    yield ("pivot", hi)
    store = lo
    for j in range(lo, hi):
        yield ("compare", j, hi)
        if a[j] < pivot:
            if store != j:
                a[store], a[j] = a[j], a[store]
                yield ("swap", store, j)
            store += 1
    if store != hi:
        a[store], a[hi] = a[hi], a[store]
        yield ("swap", store, hi)
    yield ("sorted", store)
    yield from _quick_sort(a, lo, store - 1)
    yield from _quick_sort(a, store + 1, hi)


def heap_sort(a: List[int]) -> SortGenerator:
    n = len(a)
    # 1) Build a max-heap.
    for start in range(n // 2 - 1, -1, -1):
        yield from _sift_down(a, start, n)
    # 2) Repeatedly move the max to the end and repair the heap.
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        yield ("swap", 0, end)
        yield ("sorted", end)
        yield from _sift_down(a, 0, end)


def _sift_down(a: List[int], root: int, size: int) -> SortGenerator:
    while True:
        child = 2 * root + 1
        if child >= size:
            return
        if child + 1 < size:
            yield ("compare", child, child + 1)
            if a[child + 1] > a[child]:
                child += 1
        yield ("compare", root, child)
        if a[root] < a[child]:
            a[root], a[child] = a[child], a[root]
            yield ("swap", root, child)
            root = child
        else:
            return


# --------------------------------------------------------------------------- #
# Registry + helpers
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class SortingAlgorithm:
    name: str
    func: Callable[[List[int]], SortGenerator]
    best: str
    average: str
    worst: str
    space: str
    stable: bool
    description: str

    @property
    def complexity(self) -> str:
        return (f"Best {self.best} | Avg {self.average} | Worst {self.worst} | "
                f"Space {self.space} | Stable: {'yes' if self.stable else 'no'}")


SORTING_ALGORITHMS: Dict[str, SortingAlgorithm] = {
    alg.name: alg
    for alg in [
        SortingAlgorithm(
            "Bubble Sort", bubble_sort, "O(n)", "O(n²)", "O(n²)", "O(1)", True,
            "Repeatedly walks the list swapping neighbours that are out of order. "
            "The largest value 'bubbles' to the end on every pass; stops early "
            "when a pass makes no swaps."),
        SortingAlgorithm(
            "Selection Sort", selection_sort, "O(n²)", "O(n²)", "O(n²)", "O(1)", False,
            "Finds the smallest remaining value (purple) and swaps it into the "
            "next position. Always does ~n²/2 comparisons but very few swaps."),
        SortingAlgorithm(
            "Insertion Sort", insertion_sort, "O(n)", "O(n²)", "O(n²)", "O(1)", True,
            "Grows a sorted prefix by sliding each new value left until it fits. "
            "Excellent on nearly-sorted data - try the 'Nearly sorted' pattern!"),
        SortingAlgorithm(
            "Shell Sort", shell_sort, "O(n log n)", "~O(n^1.25)", "O(n²)", "O(1)", False,
            "Insertion sort on elements that are 'gap' apart, shrinking the gap "
            "each round. Far-apart values move quickly, so the final pass is cheap."),
        SortingAlgorithm(
            "Merge Sort", merge_sort, "O(n log n)", "O(n log n)", "O(n log n)", "O(n)", True,
            "Divide and conquer: recursively sort both halves, then merge them. "
            "The shaded band shows the range currently being merged."),
        SortingAlgorithm(
            "Quick Sort", quick_sort, "O(n log n)", "O(n log n)", "O(n²)", "O(log n)", False,
            "Picks the last element as pivot (purple), partitions smaller values "
            "to its left, then recurses. Try 'Reversed' data to see its worst case."),
        SortingAlgorithm(
            "Heap Sort", heap_sort, "O(n log n)", "O(n log n)", "O(n log n)", "O(1)", False,
            "Turns the array into a max-heap (a binary tree stored in a list), "
            "then repeatedly moves the root (the maximum) to the end."),
    ]
}


def count_operations(func: Callable[[List[int]], SortGenerator], data: List[int]) -> Dict[str, int]:
    """Run a sorting generator to completion and count each kind of event.

    ``data`` is sorted in place. Returns counts for comparisons, swaps, writes
    and the total number of events ("steps").
    """
    counts = {"compare": 0, "swap": 0, "set": 0, "steps": 0}
    for event in func(data):
        counts["steps"] += 1
        if event[0] in counts:
            counts[event[0]] += 1
    return counts
