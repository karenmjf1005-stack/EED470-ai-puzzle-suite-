"""Pre-generate the 50 levels of each puzzle into data/*.json.

    python tools/make_levels.py <sudoku|minesweeper|knights|kakuro> [first last]
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from puzzles import kakuro as ka, knights as kk, minesweeper as ms, sudoku as sd  # noqa: E402


def sudoku(L):
    flat = lambda m: "".join(str(v) for row in m for v in row)
    g, sol = sd.generate(round(45 - 21 * (L - 1) / 49), seed=L)  # 45 clues -> 24 clues
    return {"p": flat(g), "s": flat(sol)}


def minesweeper(L):
    n = 6 + (L - 1) * 4 // 49  # 6x6 -> 10x10
    mines = max(4, round(n * n * (0.11 + 0.11 * (L - 1) / 49)))
    start, ml = ms.find_level(n, n, mines, L * 1000)
    return {"n": n, "mines": [list(m) for m in ml], "start": list(start)}


def knights_all():
    out, seen = {}, set()
    for L in range(1, 51):
        n = 2 if L <= 8 else 3 if L <= 24 else 4
        people = [chr(65 + i) for i in range(n)]
        rng = random.Random(L)
        while True:
            stm = kk.generate(people, rng)
            key = tuple(stm[p] for p in people)
            if key not in seen:
                seen.add(key)
                break
        out[str(L)] = {"n": n, "s": {p: list(stm[p]) for p in people}}
    return out


if __name__ == "__main__":
    name = sys.argv[1]
    a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, 50)
    f = ROOT / "data" / f"{name}_levels.json"
    f.parent.mkdir(exist_ok=True)
    if name == "knights":
        f.write_text(json.dumps(knights_all(), separators=(",", ":")))
    else:
        make = {"sudoku": sudoku, "minesweeper": minesweeper, "kakuro": ka.make_level}[name]
        cur = json.loads(f.read_text()) if f.exists() else {}
        for L in range(a, b + 1):
            cur[str(L)] = make(L)
            f.write_text(json.dumps(cur, separators=(",", ":")))
            print(name, L, flush=True)
