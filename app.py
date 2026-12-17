"""AI Puzzle Solver Suite - run with: streamlit run app.py"""
import json
import os
import random
import sys
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from puzzles import kakuro as ka
from puzzles import knights as kk
from puzzles import levels as lv
from puzzles import minesweeper as ms
from puzzles import sudoku as sd

st.set_page_config(page_title="AI Puzzle Solver Suite", page_icon="🧩", layout="centered",
                   initial_sidebar_state="collapsed")
S = st.session_state
CORAL, SAGE, WHITE, MIST = "#FF8F8F", "#B5CDAE", "#FFFFFF", "#EAF2E7"  # mistake, given, empty cells
DATA = Path(__file__).parent / "data"
TIERS = ["Beginner", "Easy", "Medium", "Hard", "Expert"]
GAMES = {"sd": "Sudoku", "ms": "Mines", "kk": "Knights", "ka": "Kakuro"}

# Theme: sage-mist background, baby-pink buttons/sidebar, sage cells.
# Phones/tablets: grid_* containers keep columns in one row (Streamlit would stack them) and every
# cell is a square (--cell) that shrinks to fit the screen; ctl_* rows wrap their buttons.
CSS = """
.stApp{background:#DCE8D6}
[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none !important}
html,body{touch-action:manipulation;-webkit-tap-highlight-color:transparent}
[data-testid="InputInstructions"]{display:none}
.block-container{padding:.8rem .5rem 3rem !important;max-width:760px}
h1{color:#3F6B47;font-size:clamp(1.4rem,6vw,2.3rem) !important;padding:0 0 .5rem !important}
[data-testid="stSidebar"]{background:#EFD3D9}
.note{background:#EFD3D9;border-radius:12px;padding:.65rem .9rem;color:#2F3E2E;margin:.25rem 0 .75rem}
.stButton button{background:#E8BCC6;color:#2F3E2E;border:1px solid #D69DAA;border-radius:10px}
.stButton button:hover:not(:disabled){background:#EDC9D1;border-color:#C98796;color:#2F3E2E}
.stButton button:disabled{opacity:1;color:#2F3E2E}
[class*='st-key-grid_']{--gap:5px;--extra:0px;--cell:min(48px,calc((min(100vw,760px) - 2rem - (var(--n) - 1) * var(--gap) - var(--extra)) / var(--n)))}
[class*='st-key-grid_'][data-testid="stVerticalBlock"],[class*='st-key-grid_'] [data-testid="stVerticalBlock"]{gap:var(--gap) !important}
[class*='st-key-grid_'] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important;gap:var(--gap) !important;justify-content:center}
[class*='st-key-grid_'] [data-testid="stMarkdownContainer"] p{margin:0}
[class*='st-key-grid_'] [data-baseweb="input"],[class*='st-key-grid_'] [data-baseweb="base-input"]{height:var(--cell) !important;min-height:0 !important;border-radius:9px !important}
[class*='st-key-grid_'] [data-baseweb="input"]{border:1.5px solid #8FAE8B !important}
[class*='st-key-grid_'] input{padding:0 !important;height:100% !important;text-align:center;font-weight:700;color:#2F3E2E !important;-webkit-text-fill-color:#2F3E2E !important;font-size:max(16px,calc(var(--cell)*.5)) !important}
[class*='st-key-grid_'] button{padding:0 !important;height:var(--cell) !important;min-height:0 !important;width:100%;border-radius:9px;background:#A9C3A3;border:1.5px solid #8FAE8B;line-height:1}
[class*='st-key-grid_'] button:hover:not(:disabled){background:#BBD2B5;border-color:#8FAE8B}
[class*='st-key-grid_'] button:disabled{background:#FFFFFF}
[class*='st-key-grid_'] button p{font-size:calc(var(--cell)*.48) !important;margin:0}
[class*='st-key-ctl_'] [data-testid="stHorizontalBlock"]{flex-wrap:wrap !important;gap:.4rem !important}
.kkb{background:#5F8566;color:#fff;font-size:max(8px,calc(var(--cell)*.28));line-height:1.1;text-align:center;border-radius:9px;
height:var(--cell);display:flex;flex-direction:column;justify-content:center}
.st-key-live{position:absolute;height:0;overflow:hidden;opacity:0;pointer-events:none}
"""
for _sel in ('[data-testid="stColumn"]', '[data-testid="column"]'):
    CSS += f"[class*='st-key-grid_'] {_sel}{{flex:0 0 var(--cell) !important;width:var(--cell) !important;min-width:0 !important}}"
    CSS += (f"[class*='st-key-grid_sd'] [data-testid=\"stHorizontalBlock\"] > {_sel}"
            ":is(:nth-child(3),:nth-child(6)){margin-right:10px}")
    CSS += f"[class*='st-key-ctl_'] {_sel}{{min-width:22% !important;flex:1 1 22% !important}}"
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# ───────────────────────── saving progress ─────────────────────────
# In the browser build the folder /mnt lives in IndexedDB (see index.html), so progress survives closing
# the site. Elsewhere set PUZZLE_SAVE=/path/progress.json to save to a file; otherwise it lasts for the session.
SAVE = Path(os.environ["PUZZLE_SAVE"]) if os.environ.get("PUZZLE_SAVE") else (
    Path("/mnt/progress.json") if sys.platform == "emscripten" else None)


def prog_save():
    if SAVE:
        try:
            SAVE.write_text(json.dumps(S.prog))
        except OSError:
            pass


if "prog" not in S:
    try:
        S.prog = json.loads(SAVE.read_text()) if SAVE else {}
    except (OSError, ValueError):
        S.prog = {}
    for _k, _v in {"done": {}, "last": {}, "saves": {}, "game": "sd"}.items():
        S.prog.setdefault(_k, _v)
    S.mist, S.gen = {}, {}


def sv(key, L):
    return S.prog["saves"].get(f"{key}:{L}", {})


def variant(key, L):
    return sv(key, L).get("v", 0)


def put(key, L, rec):
    rec = json.loads(json.dumps(rec))
    if S.prog["saves"].get(f"{key}:{L}") != rec:
        S.prog["saves"][f"{key}:{L}"] = rec
        prog_save()


def new_variant(key, L, loader):
    """Another puzzle with the same difficulty."""
    S.prog["saves"][f"{key}:{L}"] = {"v": variant(key, L) + 1}
    loader(L)


def reset_level(key, L, loader):
    S.prog["saves"][f"{key}:{L}"] = {"v": variant(key, L)}
    loader(L)


def tally(key, active):
    """Count every wrong entry once, even after it is fixed."""
    m = S.mist[key]
    if m["prev"] is not None:
        m["n"] += len(active - m["prev"])
    m["prev"] = set(active)
    return m["n"]


# ───────────────────────────── helpers ─────────────────────────────
@st.cache_data
def levels(name):
    return json.loads((DATA / f"{name}_levels.json").read_text())


def digit(text):
    """-> (value, is_valid). Blank counts as 0 and valid."""
    t = (text or "").strip()
    if t == "":
        return 0, True
    return (int(t), True) if t in list("123456789") else (0, False)


def paint(prefix, colors):
    css = "".join(f".st-key-{prefix}{k} :is([data-baseweb='input'],[data-baseweb='base-input'],input)"
                  f"{{background:{v} !important;}}" for k, v in colors.items())
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def grid_vars(name, n, extra="0px"):
    st.markdown(f"<style>[class*='st-key-grid_{name}']{{--n:{n};--extra:{extra}}}</style>",
                unsafe_allow_html=True)


def note(text):
    st.markdown(f"<div class='note'>{text}</div>", unsafe_allow_html=True)


def cells_text(cells):
    return ", ".join(f"R{r + 1}C{c + 1}" for r, c in sorted(cells))


def level_bar(key):
    done = set(S.prog["done"].get(key, []))
    S.setdefault(f"lv_{key}", S.prog["last"].get(key, 1))
    L = st.selectbox("Level", range(1, 51), key=f"lv_{key}", format_func=lambda l: (
        f"Level {l} · {TIERS[(l - 1) // 10]}" + (" ✅" if l in done else "")))
    st.progress(len(done) / 50, text=f"{len(done)}/50 levels completed")
    if S.prog["last"].get(key) != L:
        S.prog["last"][key] = L
        prog_save()
    return L, done


def next_level(key):
    S[f"lv_{key}"] = min(50, S[f"lv_{key}"] + 1)


def win(key, L, done, n, ai=False):
    if ai:
        st.warning("🤖 The AI solved this one, so it isn't marked as completed. Tap 🔀 New to try another puzzle.")
        return
    st.success(f"🎉 Solved! Mistakes this level: {n}")
    if L not in done:
        S.prog["done"].setdefault(key, []).append(L)
        prog_save()
    if L < 50:
        st.button("Next level ▶", on_click=next_level, args=(key,), key=f"next_{key}")


def controls(key, L, loader, extra):
    """Row of buttons: New puzzle, Reset, plus game-specific ones [(label, callback, args), ...]."""
    with st.container(key=f"ctl_{key}"):
        cols = st.columns(2 + len(extra))
        cols[0].button("🔀 New", key=f"b_{key}_new", on_click=new_variant, args=(key, L, loader), use_container_width=True)
        for i, (col, (label, fn, args)) in enumerate(zip(cols[1:], extra)):
            col.button(label, key=f"b_{key}_x{i}", on_click=fn, args=args, use_container_width=True)
        cols[-1].button("↩️ Reset", key=f"b_{key}_reset", on_click=reset_level, args=(key, L, loader), use_container_width=True)


# ───────────────────────────── Sudoku ─────────────────────────────
def sd_level(L):
    rec = sv("sd", L)
    if variant("sd", L):
        giv, sol = lv.sudoku(L, variant("sd", L))
    else:
        e = levels("sudoku")[str(L)]
        grid = lambda t: [[int(t[r * 9 + c]) for c in range(9)] for r in range(9)]
        giv, sol = grid(e["p"]), grid(e["s"])
    init = [[str(giv[r][c]) if giv[r][c] else rec.get("e", {}).get(f"{r}{c}", "") for c in range(9)]
            for r in range(9)]
    # Cells get their starting digits through value= under a brand-new key (never by writing to
    # session_state beforehand), so they are drawn correctly on the very first paint.
    S.gen["sd"] = S.gen.get("sd", 0) + 1
    S.sud, S.cur_sd = {"giv": giv, "sol": sol, "init": init, "stats": None, "ai": bool(rec.get("a"))}, L
    S.mist["sd"] = {"n": rec.get("m", 0), "prev": None}


def sd_read():
    p = S.sud
    g, junk = [[0] * 9 for _ in range(9)], set()
    for r in range(9):
        for c in range(9):
            v, ok = digit(S.get(f"sdc_{S.gen['sd']}_{r}{c}", p["init"][r][c]))
            g[r][c] = v
            if not ok:
                junk.add((r, c))
    return g, junk


def sd_apply(cells):
    """Hint / solve: rebuild the cells with the player's entries plus the given changes."""
    p, (cur, _) = S.sud, sd_read()
    p["init"] = [[str(cells.get((r, c), cur[r][c]) or "") for c in range(9)] for r in range(9)]
    S.gen["sd"] += 1


def sd_hint():
    p, (cur, _) = S.sud, sd_read()
    todo = [(r, c) for r in range(9) for c in range(9)
            if not p["giv"][r][c] and cur[r][c] != p["sol"][r][c]]
    if todo:
        r, c = random.choice(todo)
        sd_apply({(r, c): p["sol"][r][c]})


def sd_solve():
    p = S.sud
    g, stats = [row[:] for row in p["giv"]], {"nodes": 0, "backtracks": 0}
    t = time.perf_counter()
    ok = sd.solve(g, stats)
    p["stats"], p["ai"] = (ok, time.perf_counter() - t, stats), True
    if ok:
        sd_apply({(r, c): g[r][c] for r in range(9) for c in range(9)})


def tab_sudoku():
    L, done = level_bar("sd")
    if S.get("cur_sd") != L:
        sd_level(L)
    p = S.sud
    controls("sd", L, sd_level, [("💡 Hint", sd_hint, ()), ("🤖 Solve", sd_solve, ())])

    gid = S.gen["sd"]
    g, junk = sd_read()
    wrong = {(r, c) for r in range(9) for c in range(9)
             if g[r][c] and not p["giv"][r][c] and g[r][c] != p["sol"][r][c]}
    bad = {x for x in sd.conflicts(g) if not p["giv"][x[0]][x[1]]} | wrong | junk
    colors = {f"{gid}_{r}{c}": WHITE if (r // 3 + c // 3) % 2 == 0 else MIST for r in range(9) for c in range(9)}
    colors.update({f"{gid}_{r}{c}": SAGE for r in range(9) for c in range(9) if p["giv"][r][c]})
    colors.update({f"{gid}_{r}{c}": CORAL for r, c in bad})
    paint("sdc_", colors)

    n = tally("sd", {(x, g[x[0]][x[1]]) for x in bad})
    tail = f" · Mistakes this level: {n}"
    if junk:
        st.error("Only the digits 1-9 are allowed: " + cells_text(junk) + tail)
    elif bad:
        st.error(f"❌ Wrong: {cells_text(bad)}" + tail)
    elif all(all(row) for row in g):
        win("sd", L, done, n, p["ai"])
    else:
        note(f"{sum(row.count(0) for row in g)} cells left" + tail)
    if p["stats"]:
        ok, t, s_ = p["stats"]
        st.caption(f"AI {'solved it' if ok else 'found no solution'} in {t:.4f}s · "
                   f"{s_['nodes']} search nodes · {s_['backtracks']} backtracks (MRV backtracking)")
    put("sd", L, {"v": variant("sd", L), "m": n, "a": p["ai"],
                  "e": {f"{r}{c}": str(g[r][c]) for r in range(9) for c in range(9)
                        if g[r][c] and not p["giv"][r][c]}})

    grid_vars("sd", 9, "20px")
    with st.container(key="grid_sd"):
        for r in range(9):
            cols = st.columns(9, gap="small")
            for c in range(9):
                cols[c].text_input(f"R{r + 1}C{c + 1}", key=f"sdc_{gid}_{r}{c}", value=p["init"][r][c],
                                   max_chars=1, label_visibility="collapsed", disabled=bool(p["giv"][r][c]))
            if r in (2, 5):
                st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)


# ──────────────────────────── Minesweeper ────────────────────────────
def ms_level(L):
    rec = sv("ms", L)
    if variant("ms", L):
        n, mines, start = lv.minesweeper(L, variant("ms", L))
    else:
        e = levels("minesweeper")[str(L)]
        n, mines, start = e["n"], e["mines"], e["start"]
    g = ms.build(n, n, mines, tuple(start))
    g["sig"] = "".join(f"{r}{c}" for r, c in sorted(map(tuple, mines)))
    if rec.get("sig") != g["sig"]:  # saved for an older board of this level: start fresh
        rec = {}
    if "o" in rec:
        g["open"], g["flags"] = {tuple(x) for x in rec["o"]}, {tuple(x) for x in rec["f"]}
        g["lost"] = tuple(rec["x"]) if rec.get("x") else None
    g["ai"] = bool(rec.get("a"))
    S.ms, S.ms_msg, S.cur_ms = g, None, L
    S.mist["ms"] = {"n": rec.get("m", 0)}


def ms_click(r, c):
    g, m = S.ms, S.mist["ms"]
    g["hint"], S.ms_msg = None, None
    if S.mode_ms == "🚩 Flag":
        if (r, c) in g["flags"]:
            g["flags"].discard((r, c))
        else:
            g["flags"].add((r, c))
            m["n"] += (r, c) not in g["mines"]  # a flag on a safe cell is a mistake
    elif (r, c) not in g["flags"]:
        ms.reveal(g, r, c)
        m["n"] += bool(g["lost"])


def ms_ai(step):
    g = S.ms
    if g["lost"] or ms.won(g):
        return
    mines, safe, _ = ms.infer(ms.board(g))
    safe_c = sorted(x for x in safe if x not in g["open"] and x not in g["flags"])
    mine_c = sorted(x for x in mines if x not in g["flags"])
    g["hint"] = None
    if safe_c:
        r, c = safe_c[0]
        if step:
            ms.reveal(g, r, c)
            g["ai"] = True
            S.ms_msg = f"🤖 AI revealed R{r + 1}C{c + 1}: guaranteed safe."
        else:
            g["hint"] = (r, c)
            S.ms_msg = f"💡 R{r + 1}C{c + 1} is guaranteed safe."
    elif mine_c:
        r, c = mine_c[0]
        if step:
            g["flags"].add((r, c))
            g["ai"] = True
            S.ms_msg = f"🤖 AI flagged R{r + 1}C{c + 1}: it must be a mine."
        else:
            g["hint"] = (r, c)
            S.ms_msg = f"💡 R{r + 1}C{c + 1} must be a mine - flag it."
    else:
        S.ms_msg = "🤔 No guaranteed move left - you'll have to guess."


def ms_label(g, r, c, show):
    x = (r, c)
    if g["lost"] and x in g["mines"]:
        return "💥" if x == g["lost"] else "💣"
    if x in g["flags"]:
        return "❌" if x not in g["mines"] and show else "🚩"
    if x in g["open"]:
        n = ms.clue(g, r, c)
        return str(n) if n else "·"
    return "💡" if g["hint"] == x else "⬜"


def tab_minesweeper():
    L, done = level_bar("ms")
    if S.get("cur_ms") != L:
        ms_level(L)
    controls("ms", L, ms_level, [("💡 Hint", ms_ai, (False,)), ("🤖 Move", ms_ai, (True,))])
    with st.container(key="ctl_ms_opts"):
        st.radio("Click action", ["⛏ Reveal", "🚩 Flag"], key="mode_ms", horizontal=True)
        st.toggle("Instant mistake feedback", value=True, key="feedback_ms")

    g, n = S.ms, S.mist["ms"]["n"]
    won = ms.won(g)
    show = S.feedback_ms or bool(g["lost"])
    wrong = {f for f in g["flags"] if f not in g["mines"]}
    tail = f" · Mistakes this level: {n}"
    if g["lost"]:
        st.error(f"💥 {cells_text([g['lost']])} was a mine. Tap 🔀 New or ↩️ Reset to try again." + tail)
    elif won:
        win("ms", L, done, n, g["ai"])
    elif wrong and show:
        st.error(f"❌ No mine at {cells_text(wrong)}. Tap them in Flag mode to remove." + tail)
    else:
        note((S.get("ms_msg") or "Every level can be solved by logic alone.") +
             f" · Mines left: {len(g['mines']) - len(g['flags'])}" + tail)
    put("ms", L, {"v": variant("ms", L), "sig": g["sig"], "m": n, "a": g["ai"], "o": sorted(g["open"]),
                  "f": sorted(g["flags"]), "x": g["lost"]})

    grid_vars("ms", g["C"])
    with st.container(key="grid_ms"):
        for r in range(g["R"]):
            cols = st.columns(g["C"], gap="small")
            for c in range(g["C"]):
                cols[c].button(ms_label(g, r, c, show), key=f"msc_{r}_{c}", on_click=ms_click,
                               args=(r, c), use_container_width=True,
                               disabled=bool(g["lost"]) or won or (r, c) in g["open"])


# ───────────────────────── Knights and Knaves ─────────────────────────
def kk_level(L):
    rec = sv("kk", L)
    if variant("kk", L):
        stm = lv.knights(L, variant("kk", L))
    else:
        stm = {p: tuple(s) for p, s in levels("knights")[str(L)]["s"].items()}
    S.gen["kk"] = S.gen.get("kk", 0) + 1
    S.kkp, S.kki, S.cur_kk = stm, {p: rec.get("g", {}).get(p, "?") for p in stm}, L
    S.mist["kk"] = {"n": rec.get("m", 0), "prev": None}


def tab_knights():
    L, done = level_bar("kk")
    if S.get("cur_kk") != L:
        kk_level(L)
    stm = S.kkp
    people = list(stm)
    controls("kk", L, kk_level, [])
    st.caption("Knights always tell the truth, Knaves always lie.")
    for p in people:
        st.markdown(f"**{p}** says: “{kk.label(stm[p])}”")

    sols = kk.solve(people, stm)
    st.markdown("**Who is who?**")
    results, guesses, choices = {}, {}, ["?", "Knight", "Knave"]
    for p in people:
        c1, c2 = st.columns([2, 3])
        guesses[p] = c1.selectbox(f"{p} is a…", choices, key=f"kkg_{S.gen['kk']}_{p}",
                                  index=choices.index(S.kki[p]))
        if guesses[p] != "?":
            results[p] = any(s[p] == (guesses[p] == "Knight") for s in sols)
            c2.markdown("✅ Consistent with the statements" if results[p]
                        else f"❌ Mistake - {p} can't be a {guesses[p]}")
    n = tally("kk", {(p, guesses[p]) for p, ok in results.items() if not ok})
    if len(results) == len(people) and all(results.values()):
        win("kk", L, done, n)
    else:
        note(f"Mistakes this level: {n}")
    put("kk", L, {"v": variant("kk", L), "m": n, "g": guesses})


# ───────────────────────────── Kakuro ─────────────────────────────
def ka_level(L):
    rec = sv("ka", L)
    entry = ka.make_level(L, seed=variant("ka", L)) if variant("ka", L) else levels("kakuro")[str(L)]
    p = S.kap = ka.parse(entry)
    p["L"], p["ai"] = L, bool(rec.get("a"))
    p["init"] = {(r, c): str(p["giv"].get((r, c), "")) or rec.get("e", {}).get(f"{r}{c}", "")
                 for r in range(p["H"]) for c in range(p["W"]) if p["white"][r][c]}
    S.gen["ka"] = S.gen.get("ka", 0) + 1
    S.cur_ka, S.ka_info = L, None
    S.mist["ka"] = {"n": rec.get("m", 0), "prev": None}


def ka_read():
    p = S.kap
    g, junk = [[0] * p["W"] for _ in range(p["H"])], set()
    for (r, c), init in p["init"].items():
        v, ok = digit(S.get(f"kac_{S.gen['ka']}_{r}{c}", init))
        g[r][c] = v
        if not ok:
            junk.add((r, c))
    return g, junk


def ka_apply(cells):
    p, (cur, _) = S.kap, ka_read()
    p["init"] = {x: str(cells.get(x, cur[x[0]][x[1]]) or "") for x in p["init"]}
    S.gen["ka"] += 1


def ka_hint():
    p, (cur, _) = S.kap, ka_read()
    todo = [x for x in p["init"] if x not in p["giv"] and cur[x[0]][x[1]] != p["sol"][x[0]][x[1]]]
    if todo:
        r, c = random.choice(todo)
        ka_apply({(r, c): p["sol"][r][c]})


def ka_solve():
    p = S.kap
    t = time.perf_counter()
    sols, nodes, _ = ka.solve(p["runs"], p["giv"], 1)
    S.ka_info, p["ai"] = (bool(sols), time.perf_counter() - t, nodes), True
    if sols:
        ka_apply(sols[0])


def tab_kakuro():
    L, done = level_bar("ka")
    if S.get("cur_ka") != L:
        ka_level(L)
    p = S.kap
    H, W = p["H"], p["W"]
    controls("ka", L, ka_level, [("💡 Hint", ka_hint, ()), ("🤖 Solve", ka_solve, ())])

    gid = S.gen["ka"]
    g, junk = ka_read()
    errs = ka.bad_runs(g, p["runs"])
    whites = list(p["init"])
    wrong = {x for x in whites if g[x[0]][x[1]] and x not in p["giv"] and g[x[0]][x[1]] != p["sol"][x[0]][x[1]]}
    bad = wrong | junk
    paint("kac_", {**{f"{gid}_{r}{c}": WHITE for r, c in whites}, **{f"{gid}_{r}{c}": SAGE for r, c in p["giv"]},
                   **{f"{gid}_{r}{c}": CORAL for r, c in bad}})

    n = tally("ka", {(x, g[x[0]][x[1]]) for x in bad})
    tail = f" · Mistakes this level: {n}"
    if junk:
        st.error("Only the digits 1-9 are allowed: " + cells_text(junk) + tail)
    elif wrong or errs:
        why = "; ".join(f"{'Row' if p['runs'][i][3] == 'h' else 'Column'} with sum {p['runs'][i][0]} {m}"
                        for i, m in errs[:3])
        st.error(f"❌ {why or cells_text(wrong)}" + tail)
    elif all(g[r][c] for r, c in whites):
        win("ka", L, done, n, p["ai"])
    else:
        note(f"{sum(1 for r, c in whites if not g[r][c])} cells left" + tail)
    if S.get("ka_info"):
        ok, t, nodes = S.ka_info
        st.caption(f"AI {'solved it' if ok else 'found no solution'} in {t:.4f}s · {nodes} search nodes "
                   "(constraint propagation + MRV)")
    put("ka", L, {"v": variant("ka", L), "m": n, "a": p["ai"],
                  "e": {f"{r}{c}": str(g[r][c]) for r, c in whites if g[r][c] and (r, c) not in p["giv"]}})

    grid_vars("ka", W)
    with st.container(key="grid_ka"):
        for r in range(H):
            cols = st.columns(W, gap="small")
            for c in range(W):
                if p["white"][r][c]:
                    cols[c].text_input(f"R{r + 1}C{c + 1}", key=f"kac_{gid}_{r}{c}", value=p["init"][(r, c)],
                                       max_chars=1, label_visibility="collapsed", disabled=(r, c) in p["giv"])
                else:
                    cl = p["clues"].get((r, c), {})
                    txt = "<br>".join(([f"↓{cl['v']}"] if "v" in cl else []) +
                                      ([f"→{cl['h']}"] if "h" in cl else []))
                    cols[c].markdown(f"<div class='kkb'>{txt}</div>", unsafe_allow_html=True)
    st.caption("Dark cells: ↓ sum of the run below, → sum of the run to the right. Sage digits are given.")


# ───────────────────────────── Layout ─────────────────────────────
st.title("🧩 AI Puzzle Solver Suite")
with st.sidebar:
    st.header("How the AI works")
    st.markdown(
        "- **Sudoku**: backtracking with MRV (fill the most constrained cell first)\n"
        "- **Minesweeper**: logical inference from clues, including subset reasoning\n"
        "- **Knights & Knaves**: model checking and propositional resolution\n"
        "- **Kakuro**: sum-combination constraint propagation + MRV backtracking\n\n"
        "50 levels per puzzle. Your progress is saved in this browser.")

S.setdefault("game", S.prog["game"] if S.prog["game"] in GAMES else "sd")
if hasattr(st, "segmented_control"):
    pick = st.segmented_control("Game", list(GAMES), key="game", format_func=GAMES.get,
                                label_visibility="collapsed")
else:
    pick = st.radio("Game", list(GAMES), key="game", format_func=GAMES.get, horizontal=True,
                    label_visibility="collapsed")
game = pick or S.prog["game"]
if S.prog["game"] != game:
    S.prog["game"] = game
    prog_save()
# only the game on screen is built, which keeps every tap fast on phones
{"sd": tab_sudoku, "ms": tab_minesweeper, "kk": tab_knights, "ka": tab_kakuro}[game]()


# Live checking: Streamlit normally submits a text box only on Enter or when you tap away.
# This script (run once, in the page itself) presses Enter for you right after every digit.
LIVE_CODE = """(function () {
  if (window.__liveTyping) return;
  window.__liveTyping = true;
  document.addEventListener('input', function (e) {
    var el = e.target;
    if (!el || el.tagName !== 'INPUT' || !el.closest("[class*='st-key-grid_']")) return;
    setTimeout(function () {
      ['keydown', 'keypress', 'keyup'].forEach(function (t) {
        el.dispatchEvent(new KeyboardEvent(t, {key: 'Enter', code: 'Enter', keyCode: 13, charCode: 13,
                                              which: 13, bubbles: true, cancelable: true}));
      });
    }, 0);
  }, true);
})();"""
LIVE_HTML = ("<script>var d = window.parent.document; if (!d.getElementById('live-typing')) {"
             "var s = d.createElement('script'); s.id = 'live-typing'; "
             f"s.textContent = {json.dumps(LIVE_CODE)}; d.head.appendChild(s);}}</script>")
with st.container(key="live"):
    if hasattr(st, "iframe"):  # newer Streamlit; components.html is being retired
        st.iframe(LIVE_HTML, height=1)
    else:  # older Streamlit (e.g. the in-browser build)
        components.html(LIVE_HTML, height=0)
