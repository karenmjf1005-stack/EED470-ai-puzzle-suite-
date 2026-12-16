"""Knights and Knaves: model checking + propositional resolution."""
from itertools import combinations, product


def options(people):
    out = []
    for x in people:
        out += [("knight", x, None), ("knave", x, None)]
    for x, y in combinations(people, 2):
        out += [(k, x, y) for k in ("same", "diff", "both", "either", "neither")]
    return out + [("anyknave", None, None), ("oneknight", None, None)]


LABELS = {"knight": "{x} is a Knight", "knave": "{x} is a Knave",
          "same": "{x} and {y} are the same type", "diff": "{x} and {y} are different types",
          "both": "{x} and {y} are both Knights", "either": "At least one of {x} and {y} is a Knight",
          "neither": "{x} and {y} are both Knaves", "anyknave": "At least one of us is a Knave",
          "oneknight": "Exactly one of us is a Knight"}


def label(s):
    k, x, y = s
    return LABELS[k].format(x=x, y=y)


def holds(s, a):
    k, x, y = s
    if k == "anyknave":
        return not all(a.values())
    if k == "oneknight":
        return sum(a.values()) == 1
    X, Y = a[x], a.get(y)
    return bool({"knight": X, "knave": not X, "same": X == Y, "diff": X != Y,
                 "both": X and Y, "either": X or Y, "neither": not X and not Y}[k])


def _models(people):
    for vals in product([True, False], repeat=len(people)):
        yield dict(zip(people, vals))


def _consistent(people, stm, a):
    # Knights tell the truth, Knaves lie: identity == truth of own statement
    return all(a[p] == holds(stm[p], a) for p in people)


def solve(people, stm):
    """Model checking: every assignment consistent with all statements."""
    return [a for a in _models(people) if _consistent(people, stm, a)]


def resolve(c1, c2):
    out = set()
    for lit in c1:
        if -lit in c2:
            new = (c1 - {lit}) | (c2 - {-lit})
            if not any(-x in new for x in new):
                out.add(frozenset(new))
    return out


def closure(clauses):
    clauses = set(clauses)
    while True:
        new = set()
        lst = list(clauses)
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                new |= resolve(lst[i], lst[j])
        if new <= clauses:
            return clauses
        clauses |= new


def resolution(people, stm):
    """Build a CNF knowledge base, run resolution, return what it proves."""
    var = {p: i + 1 for i, p in enumerate(people)}
    kb = {frozenset(-var[p] if a[p] else var[p] for p in people)
          for a in _models(people) if not _consistent(people, stm, a)}
    derived = closure(kb)
    proven = {}
    for p in people:
        if frozenset([var[p]]) in derived:
            proven[p] = True
        elif frozenset([-var[p]]) in derived:
            proven[p] = False
    return proven


def generate(people, rng):
    opts = options(people)
    for _ in range(5000):
        stm = {p: rng.choice(opts) for p in people}
        if len(solve(people, stm)) == 1:
            break
    return stm
