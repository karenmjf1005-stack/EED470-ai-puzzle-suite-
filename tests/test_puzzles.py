import copy
import json
from pathlib import Path

from puzzles import kakuro as ka, knights as kk, minesweeper as ms, sudoku as sd

DATA = Path(__file__).resolve().parents[1] / "data"
PUZZLE = [[5,3,0,0,7,0,0,0,0],[6,0,0,1,9,5,0,0,0],[0,9,8,0,0,0,0,6,0],
          [8,0,0,0,6,0,0,0,3],[4,0,0,8,0,3,0,0,1],[7,0,0,0,2,0,0,0,6],
          [0,6,0,0,0,0,2,8,0],[0,0,0,4,1,9,0,0,5],[0,0,0,0,8,0,0,7,9]]


def levels(name):
    return json.loads((DATA / f"{name}_levels.json").read_text())


def test_sudoku_solves_and_flags_duplicates():
    g = copy.deepcopy(PUZZLE)
    assert sd.solve(g) and not sd.conflicts(g) and all(all(r) for r in g)
    h = copy.deepcopy(PUZZLE)
    h[0][1] = 5
    assert {(0, 0), (0, 1)} <= sd.conflicts(h)


def test_knights_default_puzzle():
    stm = {"A": ("knave", "B", None), "B": ("diff", "A", "B")}
    assert kk.solve(["A", "B"], stm) == [{"A": False, "B": True}]
    assert kk.resolution(["A", "B"], stm) == {"A": False, "B": True}


def test_minesweeper_contradiction():
    assert ms.infer([[2, None]])[2]


def test_kakuro_run_error():
    assert ka.run_error([1, 3], 4) is None
    assert ka.run_error([2, 2], 4) == "repeats a digit"
    assert ka.run_error([0, 0], 2) is not None


def test_every_puzzle_has_50_levels():
    for name in ("sudoku", "minesweeper", "knights", "kakuro"):
        assert sorted(map(int, levels(name))) == list(range(1, 51))


def test_sudoku_levels_are_unique():
    for e in levels("sudoku").values():
        g = [[int(e["p"][r * 9 + c]) for c in range(9)] for r in range(9)]
        assert sd.count_solutions(g) == 1


def test_minesweeper_levels_need_no_guessing():
    for e in levels("minesweeper").values():
        n, start = e["n"], tuple(e["start"])
        g = ms.build(n, n, e["mines"], start)
        assert not ms.won(g) and n * n - len(e["mines"]) - len(g["open"]) >= 6  # real work left
        assert ms.solvable(g)


def test_knights_levels_have_one_answer():
    for e in levels("knights").values():
        stm = {p: tuple(s) for p, s in e["s"].items()}
        assert len(kk.solve(list(stm), stm)) == 1


def test_kakuro_levels_are_unique_and_grow_to_8x10():
    data = levels("kakuro")
    for e in data.values():
        p = ka.parse(e)
        sols, _, capped = ka.solve(p["runs"], p["giv"], 2)
        assert len(sols) == 1 and not capped
        assert {x: p["sol"][x[0]][x[1]] for x in sols[0]} == sols[0]
    last = ka.parse(data["50"])
    assert (last["H"], last["W"]) == (8, 10)


def test_level_variants_keep_the_difficulty_and_stay_solvable():
    from puzzles import levels as lv
    g, _ = lv.sudoku(30, 2)
    assert sd.count_solutions(g) == 1
    n, mines, start = lv.minesweeper(30, 1)
    assert ms.solvable(ms.build(n, n, mines, tuple(start)))
    stm = lv.knights(30, 3)
    assert len(stm) == 4 and len(kk.solve(list(stm), stm)) == 1
    p = ka.parse(lv.kakuro(50, 1))
    sols, _, capped = ka.solve(p["runs"], p["giv"], 2)
    assert len(sols) == 1 and not capped and (p["H"], p["W"]) == (8, 10)
