"""Kakuro with black clue cells: layout + puzzle generator and a bitmask constraint solver."""
import random
from functools import lru_cache
from itertools import combinations

SIZES = [(4, 4), (4, 5), (5, 5), (5, 6), (6, 6), (6, 7), (7, 7), (7, 8), (8, 8), (8, 9), (8, 10)]


def level_size(level):
    return SIZES[(level - 1) * len(SIZES) // 50]


def layout_runs(white):
    """Maximal white runs of length >= 2 as (clue_cell, 'h'|'v', cells). Row 0 / column 0 must be black."""
    H, W = len(white), len(white[0])
    out = []
    for r in range(H):
        c = 0
        while c < W:
            if white[r][c]:
                s = c
                while c < W and white[r][c]:
                    c += 1
                if c - s >= 2:
                    out.append(((r, s - 1), "h", [(r, k) for k in range(s, c)]))
            else:
                c += 1
    for c in range(W):
        r = 0
        while r < H:
            if white[r][c]:
                s = r
                while r < H and white[r][c]:
                    r += 1
                if r - s >= 2:
                    out.append(((s - 1, c), "v", [(k, c) for k in range(s, r)]))
            else:
                r += 1
    return out


def runs_with_sums(white, sol):
    """-> list of (target, cells, clue_cell, direction)."""
    return [(sum(sol[r][c] for r, c in cells), cells, cc, d) for cc, d, cells in layout_runs(white)]


def parse(entry):
    lay = entry["lay"]
    white = [[ch == "." for ch in row] for row in lay]
    sol = [[int(ch) for ch in row] for row in entry["sol"]]
    giv = {(r, c): int(ch) for r, row in enumerate(entry["giv"]) for c, ch in enumerate(row) if ch != "0"}
    runs = runs_with_sums(white, sol)
    clues = {}
    for t, _, cc, d in runs:
        clues.setdefault(cc, {})[d] = t
    return {"H": len(lay), "W": len(lay[0]), "white": white, "sol": sol, "giv": giv,
            "runs": runs, "clues": clues}


def run_error(vals, target):
    """None if the run can still work out, else a short reason."""
    got = [v for v in vals if v]
    k = len(vals) - len(got)
    if len(got) != len(set(got)):
        return "repeats a digit"
    left = target - sum(got)
    if k == 0:
        return None if left == 0 else f"adds up to {sum(got)}"
    free = [d for d in range(1, 10) if d not in got]
    if k > len(free) or not sum(free[:k]) <= left <= sum(free[-k:]):
        return "can no longer reach its sum"
    return None


def bad_runs(g, runs):
    """g[r][c] -> [(run_index, reason)] for runs that are already broken."""
    out = []
    for i, (target, cells, *_) in enumerate(runs):
        msg = run_error([g[r][c] for r, c in cells], target)
        if msg:
            out.append((i, msg))
    return out


# ───────────── solver ─────────────
class _Cap(Exception):
    pass


@lru_cache(maxsize=None)
def _combos(k, t):
    return tuple(sum(1 << d for d in cb) for cb in combinations(range(1, 10), k) if sum(cb) == t)


@lru_cache(maxsize=None)
def _allowed(k, t, used):
    m = 0
    for cm in _combos(k, t):
        if not cm & used:
            m |= cm
    return m


def solve(runs, givens=None, limit=2, cap=30000):
    """MRV search; each run only allows digits that fit some unused combination for its remaining sum.
    Returns (solutions as {cell: digit}, nodes, hit_cap)."""
    cells = sorted({x for _, cs, *_ in runs for x in cs})
    of = {x: [] for x in cells}
    for i, (_, cs, *_) in enumerate(runs):
        for x in cs:
            of[x].append(i)
    used = [0] * len(runs)
    left = [t for t, *_ in runs]
    cnt = [len(cs) for _, cs, *_ in runs]
    val, sols, nodes = {}, [], [0]

    def put(x, d, s=1):
        for i in of[x]:
            used[i] ^= 1 << d
            left[i] -= s * d
            cnt[i] -= s

    for x, d in (givens or {}).items():
        if any(used[i] >> d & 1 for i in of[x]):
            return [], 0, False
        put(x, d)
        val[x] = d

    def rec():
        nodes[0] += 1
        if nodes[0] > cap:
            raise _Cap
        al = []
        for i in range(len(runs)):
            m = _allowed(cnt[i], left[i], used[i]) if cnt[i] else int(left[i] == 0)
            if not m:
                return
            al.append(m)
        best = None
        for x in cells:
            if x not in val:
                m = al[of[x][0]] & al[of[x][1]]
                n = bin(m).count("1")
                if n == 0:
                    return
                if best is None or n < best[0]:
                    best = (n, x, m)
                if n == 1:
                    break
        if best is None:
            sols.append(dict(val))
            return
        _, x, m = best
        for d in range(1, 10):
            if m >> d & 1:
                put(x, d)
                val[x] = d
                rec()
                del val[x]
                put(x, d, -1)
                if len(sols) >= limit:
                    return

    try:
        rec()
    except _Cap:
        return sols, nodes[0], True
    return sols, nodes[0], False


# ───────────── generator (used offline by tools/make_levels.py) ─────────────
def _span(white, r, c, dr, dc):
    n = 1
    for s in (1, -1):
        rr, cc = r + s * dr, c + s * dc
        while 0 <= rr < len(white) and 0 <= cc < len(white[0]) and white[rr][cc]:
            n += 1
            rr, cc = rr + s * dr, cc + s * dc
    return n


def make_layout(H, W, density, rng):
    while True:
        white = [[r > 0 and c > 0 and rng.random() > density for c in range(W)] for r in range(H)]
        changed = True
        while changed:  # every white cell needs a run of >= 2 in both directions
            changed = False
            for r in range(1, H):
                for c in range(1, W):
                    if white[r][c] and (_span(white, r, c, 0, 1) < 2 or _span(white, r, c, 1, 0) < 2):
                        white[r][c] = False
                        changed = True
        if sum(map(sum, white)) >= 0.55 * (H - 1) * (W - 1):
            return white


def fill(white, rng):
    H, W = len(white), len(white[0])
    runs = layout_runs(white)
    of = {}
    for i, (_, _, cs) in enumerate(runs):
        for x in cs:
            of.setdefault(x, []).append(i)
    used = [set() for _ in runs]
    order = [(r, c) for r in range(H) for c in range(W) if white[r][c]]
    sol = [[0] * W for _ in range(H)]
    budget = [20000]

    def rec(i):
        if i == len(order):
            return True
        budget[0] -= 1
        if budget[0] < 0:
            return False
        r, c = order[i]
        ds = list(range(1, 10))
        rng.shuffle(ds)
        for d in ds:
            if all(d not in used[j] for j in of[(r, c)]):
                sol[r][c] = d
                for j in of[(r, c)]:
                    used[j].add(d)
                if rec(i + 1):
                    return True
                for j in of[(r, c)]:
                    used[j].discard(d)
        sol[r][c] = 0
        return False

    return sol if rec(0) else None


def _make_unique(runs, sol, rng):
    """Add the fewest given digits that make the solution unique."""
    cells = sorted({x for _, cs, *_ in runs for x in cs})
    givens = {}
    while True:
        sols, _, capped = solve(runs, givens, 2)
        if not capped and len(sols) == 1:
            break
        pool = ([x for x in cells if x not in givens] if capped or len(sols) < 2
                else [x for x in cells if sols[0][x] != sols[1][x]])
        x = rng.choice(pool)
        givens[x] = sol[x[0]][x[1]]
    for x in rng.sample(sorted(givens), len(givens)):  # prune givens that turned out redundant
        trial = {k: v for k, v in givens.items() if k != x}
        s, _, cp = solve(runs, trial, 2)
        if not cp and len(s) == 1:
            givens = trial
    return givens


def make_level(level, seed=0):
    rng = random.Random(f"kakuro-{level}-{seed}")
    H, W = level_size(level)
    while True:
        white = make_layout(H, W, 0.18 + 0.08 * level / 50, rng)
        sol = fill(white, rng)
        if sol is None:
            continue
        givens = _make_unique(runs_with_sums(white, sol), sol, rng)
        return {"lay": ["".join("." if w else "#" for w in row) for row in white],
                "sol": ["".join(str(v) for v in row) for row in sol],
                "giv": ["".join(str(givens.get((r, c), 0)) for c in range(W)) for r in range(H)]}
