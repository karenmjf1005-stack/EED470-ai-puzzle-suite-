"""Alternative puzzles for a level (variant 1, 2, ...): same difficulty, different puzzle."""
import random

from . import kakuro as ka, knights as kk, minesweeper as ms, sudoku as sd


def sudoku(L, v):
    return sd.generate(round(45 - 21 * (L - 1) / 49), seed=L + 1000 * v)


def minesweeper(L, v):
    n = 6 + (L - 1) * 4 // 49
    mines = max(4, round(n * n * (0.11 + 0.11 * (L - 1) / 49)))
    start, ml = ms.find_level(n, n, mines, L * 1000 + 100000 * v)
    return n, [list(m) for m in ml], list(start)


def knights(L, v):
    people = [chr(65 + i) for i in range(2 if L <= 8 else 3 if L <= 24 else 4)]
    return kk.generate(people, random.Random(L * 100 + v))


def kakuro(L, v):
    return ka.make_level(L, seed=v)
