"""Sudoku: MRV (minimum remaining values) backtracking."""
import copy
import random


def candidates(g, r, c):
    used = {g[r][i] for i in range(9)} | {g[i][c] for i in range(9)}
    br, bc = r // 3 * 3, c // 3 * 3
    used |= {g[br + i][bc + j] for i in range(3) for j in range(3)}
    return [n for n in range(1, 10) if n not in used]


def _pick(g):
    """Empty cell with the fewest candidates, as (row, col, candidates)."""
    best = None
    for r in range(9):
        for c in range(9):
            if g[r][c] == 0:
                cand = candidates(g, r, c)
                if best is None or len(cand) < len(best[2]):
                    best = (r, c, cand)
                    if len(cand) <= 1:
                        return best
    return best


def solve(g, stats=None):
    stats = stats if stats is not None else {"nodes": 0, "backtracks": 0}
    cell = _pick(g)
    if cell is None:
        return True
    r, c, cand = cell
    for n in cand:
        stats["nodes"] += 1
        g[r][c] = n
        if solve(g, stats):
            return True
        g[r][c] = 0
        stats["backtracks"] += 1
    return False


def count_solutions(g, limit=2):
    cell = _pick(g)
    if cell is None:
        return 1
    r, c, cand = cell
    total = 0
    for n in cand:
        g[r][c] = n
        total += count_solutions(g, limit - total)
        g[r][c] = 0
        if total >= limit:
            break
    return total


def conflicts(g):
    """Cells that repeat a digit in their row, column or 3x3 box."""
    units = [[(r, c) for c in range(9)] for r in range(9)]
    units += [[(r, c) for r in range(9)] for c in range(9)]
    units += [[(br + i, bc + j) for i in range(3) for j in range(3)]
              for br in (0, 3, 6) for bc in (0, 3, 6)]
    bad = set()
    for unit in units:
        seen = {}
        for r, c in unit:
            if g[r][c]:
                seen.setdefault(g[r][c], []).append((r, c))
        for cells in seen.values():
            if len(cells) > 1:
                bad.update(cells)
    return bad


def parse(text):
    rows = [ln.replace(" ", "") for ln in text.strip().splitlines() if ln.strip()]
    if len(rows) != 9:
        raise ValueError("Need exactly 9 rows.")
    g = []
    for i, line in enumerate(rows, 1):
        if any(not (ch.isdigit() or ch == ".") for ch in line):
            raise ValueError(f"Row {i} has an invalid character (use digits, 0 or . for blanks).")
        if len(line) != 9:
            raise ValueError(f"Row {i} must have exactly 9 digits.")
        g.append([0 if ch in ".0" else int(ch) for ch in line])
    return g


def generate(clues=32, seed=None):
    """Random puzzle with a unique solution. Returns (puzzle, solution)."""
    rng = random.Random(seed)
    g = [[0] * 9 for _ in range(9)]
    for b in (0, 3, 6):
        nums = list(range(1, 10))
        rng.shuffle(nums)
        for i in range(3):
            for j in range(3):
                g[b + i][b + j] = nums.pop()
    solve(g)
    sol = copy.deepcopy(g)
    cells = [(r, c) for r in range(9) for c in range(9)]
    rng.shuffle(cells)
    left = 81
    for r, c in cells:
        if left <= clues:
            break
        old, g[r][c] = g[r][c], 0
        if count_solutions(g) == 1:
            left -= 1
        else:
            g[r][c] = old
    return g, sol
