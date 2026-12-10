"""Searching algorithms on a sorted list, written as generators.

Every event carries a human-readable message as its last element so the GUI
can show a step-by-step explanation log.

Event vocabulary
----------------
("check", i, msg)        the value at index i is inspected (one comparison)
("range", lo, hi, msg)   the target can only be inside lo..hi
("found", i, msg)        the target is at index i
("not_found", msg)       the target is not in the list
"""

from dataclasses import dataclass
from math import isqrt
from typing import Callable, Dict, Generator, List, Optional, Tuple

SearchGenerator = Generator[Tuple, None, None]


def linear_search(a: List[int], target: int) -> SearchGenerator:
    for i, value in enumerate(a):
        relation = "==" if value == target else "!="
        yield ("check", i, f"Index {i}: {value} {relation} {target}")
        if value == target:
            yield ("found", i, f"Found {target} at index {i}.")
            return
    yield ("not_found", f"Checked every element - {target} is not in the list.")


def binary_search(a: List[int], target: int) -> SearchGenerator:
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        yield ("range", lo, hi, f"Search window is indices [{lo} .. {hi}].")
        mid = (lo + hi) // 2
        value = a[mid]
        if value == target:
            yield ("check", mid, f"Middle index {mid} holds {value} == {target}.")
            yield ("found", mid, f"Found {target} at index {mid}.")
            return
        if value < target:
            yield ("check", mid, f"Middle index {mid} holds {value} < {target}: discard the left half.")
            lo = mid + 1
        else:
            yield ("check", mid, f"Middle index {mid} holds {value} > {target}: discard the right half.")
            hi = mid - 1
    yield ("not_found", f"The window is empty - {target} is not in the list.")


def jump_search(a: List[int], target: int) -> SearchGenerator:
    n = len(a)
    if n == 0:
        yield ("not_found", "The list is empty.")
        return
    step = max(1, isqrt(n))
    start = 0
    block_end = 0
    while True:
        block_end = min(start + step, n) - 1
        value = a[block_end]
        if value >= target:
            yield ("check", block_end,
                   f"Jump to index {block_end}: {value} >= {target}, so the target must be in this block.")
            break
        yield ("check", block_end, f"Jump to index {block_end}: {value} < {target}, jump {step} further.")
        start += step
        if start >= n:
            yield ("not_found", f"Jumped past the end - {target} is larger than every element.")
            return
    yield ("range", start, block_end, f"Scan block [{start} .. {block_end}] one by one.")
    for i in range(start, block_end + 1):
        value = a[i]
        relation = "==" if value == target else ("<" if value < target else ">")
        yield ("check", i, f"Index {i}: {value} {relation} {target}")
        if value == target:
            yield ("found", i, f"Found {target} at index {i}.")
            return
        if value > target:
            break
    yield ("not_found", f"{target} is not in the list.")


def interpolation_search(a: List[int], target: int) -> SearchGenerator:
    lo, hi = 0, len(a) - 1
    while lo <= hi and a[lo] <= target <= a[hi]:
        yield ("range", lo, hi, f"Target is between a[{lo}]={a[lo]} and a[{hi}]={a[hi]}.")
        if a[hi] == a[lo]:
            pos = lo
        else:
            # Guess the position assuming the values grow roughly linearly.
            pos = lo + (target - a[lo]) * (hi - lo) // (a[hi] - a[lo])
        value = a[pos]
        if value == target:
            yield ("check", pos, f"Estimated position {pos} holds {value} == {target}.")
            yield ("found", pos, f"Found {target} at index {pos}.")
            return
        if value < target:
            yield ("check", pos, f"Estimated position {pos} holds {value} < {target}: move right.")
            lo = pos + 1
        else:
            yield ("check", pos, f"Estimated position {pos} holds {value} > {target}: move left.")
            hi = pos - 1
    yield ("not_found", f"{target} is outside the remaining range - not in the list.")


@dataclass(frozen=True)
class SearchAlgorithm:
    name: str
    func: Callable[[List[int], int], SearchGenerator]
    complexity: str
    description: str


SEARCH_ALGORITHMS: Dict[str, SearchAlgorithm] = {
    alg.name: alg
    for alg in [
        SearchAlgorithm(
            "Linear Search", linear_search, "O(n)",
            "Checks every element from left to right. Works on any list, sorted or not."),
        SearchAlgorithm(
            "Binary Search", binary_search, "O(log n)",
            "Looks at the middle of the window and throws away the half that cannot "
            "contain the target. Needs a sorted list."),
        SearchAlgorithm(
            "Jump Search", jump_search, "O(√n)",
            "Jumps ahead √n elements at a time until it overshoots the target, "
            "then scans that single block linearly."),
        SearchAlgorithm(
            "Interpolation Search", interpolation_search, "O(log log n) avg, O(n) worst",
            "Guesses where the target should be from its value (like opening a "
            "phone book near 'S' for 'Smith'). Very fast on evenly spread data."),
    ]
}


def run_search(func: Callable[[List[int], int], SearchGenerator], a: List[int],
               target: int) -> Tuple[Optional[int], int]:
    """Run a search to completion. Returns (index or None, number of checks)."""
    checks = 0
    found = None
    for event in func(a, target):
        if event[0] == "check":
            checks += 1
        elif event[0] == "found":
            found = event[1]
    return found, checks
