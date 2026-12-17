"""Minesweeper: logical inference (single-clue + subset rules)."""
import random


def neighbors(r, c, R, C):
    return [(r + dr, c + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)
            if (dr or dc) and 0 <= r + dr < R and 0 <= c + dc < C]


def infer(board):
    """board: rows of None (hidden) or clue ints.
    Returns (known_mines, known_safe, contradiction)."""
    R, C = len(board), len(board[0])
    mines = set()
    safe = {(r, c) for r in range(R) for c in range(C) if board[r][c] is not None}
    changed = True
    while changed:
        changed, cons = False, []
        for r in range(R):
            for c in range(C):
                clue = board[r][c]
                if clue is None:
                    continue
                nb = neighbors(r, c, R, C)
                unk = {x for x in nb if board[x[0]][x[1]] is None
                       and x not in mines and x not in safe}
                rem = clue - sum(x in mines for x in nb)
                if rem < 0 or rem > len(unk):
                    return mines, safe, True
                if unk:
                    cons.append((unk, rem))
                    if rem == 0:
                        changed |= not unk <= safe
                        safe |= unk
                    elif rem == len(unk):
                        changed |= not unk <= mines
                        mines |= unk
        for a, ma in cons:
            for b, mb in cons:
                if a < b:
                    diff, rem = b - a, mb - ma
                    if rem < 0 or rem > len(diff):
                        return mines, safe, True
                    if rem == 0:
                        changed |= not diff <= safe
                        safe |= diff
                    elif rem == len(diff):
                        changed |= not diff <= mines
                        mines |= diff
    return mines, safe, bool(mines & safe)


def parse_board(text):
    rows = []
    for line in text.strip().splitlines():
        cells = line.split() if " " in line.strip() else list(line.strip())
        row = []
        for ch in cells:
            if ch == "?":
                row.append(None)
            elif ch.isdigit() and int(ch) <= 8:
                row.append(int(ch))
            else:
                raise ValueError("Use digits 0-8 for clues and ? for hidden cells.")
        rows.append(row)
    if not rows or any(len(x) != len(rows[0]) for x in rows):
        raise ValueError("All rows must have the same number of cells.")
    return rows


def _spec(R, C, n, rng):
    start = (rng.randrange(R), rng.randrange(C))
    ban = set(neighbors(*start, R, C)) | {start}  # opening move is a 0 and cascades
    free = [(r, c) for r in range(R) for c in range(C) if (r, c) not in ban]
    return start, sorted(rng.sample(free, n))


def build(R, C, mines, start):
    g = {"R": R, "C": C, "mines": {tuple(m) for m in mines}, "open": set(),
         "flags": set(), "lost": None, "hint": None}
    reveal(g, *start)
    return g


def new_game(R=6, C=6, n=5, seed=None):
    start, mines = _spec(R, C, n, random.Random(seed))
    return build(R, C, mines, start)


def clue(g, r, c):
    return sum(x in g["mines"] for x in neighbors(r, c, g["R"], g["C"]))


def reveal(g, r, c):
    if (r, c) in g["mines"]:
        g["lost"] = (r, c)
        return
    stack = [(r, c)]
    while stack:
        cell = stack.pop()
        if cell in g["open"] or cell in g["flags"]:
            continue
        g["open"].add(cell)
        if clue(g, *cell) == 0:
            stack += neighbors(*cell, g["R"], g["C"])


def board(g):
    return [[clue(g, r, c) if (r, c) in g["open"] else None for c in range(g["C"])]
            for r in range(g["R"])]


def won(g):
    return not g["lost"] and len(g["open"]) == g["R"] * g["C"] - len(g["mines"])


def solvable(g):
    """Can the logic engine clear the whole board without guessing?"""
    while True:
        _, safe, bad = infer(board(g))
        todo = [x for x in safe if x not in g["open"]]
        if bad or not todo:
            return won(g)
        for x in todo:
            reveal(g, *x)


def find_level(R, C, n, seed0, min_hidden=0.3):
    """A board the logic engine can clear without guessing, whose opening move leaves
    at least `min_hidden` of the safe cells still hidden (so there is real work to do)."""
    need = max(6, int(min_hidden * (R * C - n)))
    for k in range(50000):
        start, mines = _spec(R, C, n, random.Random(seed0 + k))
        g = build(R, C, mines, start)
        if R * C - n - len(g["open"]) >= need and solvable(g):
            return start, mines
    raise RuntimeError("no suitable board found")
