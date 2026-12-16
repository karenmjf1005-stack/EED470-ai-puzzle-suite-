"""AI Puzzle Solver Suite - run with: streamlit run app.py"""
import json
import random
import time
from pathlib import Path

import streamlit as st

from puzzles import kakuro as ka
from puzzles import knights as kk
from puzzles import minesweeper as ms
from puzzles import sudoku as sd

st.set_page_config(page_title="AI Puzzle Solver Suite", page_icon="🧩", layout="centered")
S = st.session_state
RED, GREY = "#fecaca", "#e5e7eb"
DATA = Path(__file__).parent / "data"
TIERS = ["Beginner", "Easy", "Medium", "Hard", "Expert"]

# Phone support: Streamlit stacks columns on narrow screens, which breaks grids.
# Containers keyed grid_* keep their columns in one row; ctl_* rows wrap into rows of 3.
CSS = """
[data-testid="InputInstructions"]{display:none}
.block-container{padding:1rem .5rem 3rem !important}
[class*='st-key-grid_']{max-width:520px}
[class*='st-key-grid_'][data-testid="stVerticalBlock"],[class*='st-key-grid_'] [data-testid="stVerticalBlock"]{gap:2px !important}
[class*='st-key-grid_'] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important;gap:2px !important}
[class*='st-key-grid_'] [data-testid="stMarkdownContainer"] p{margin:0}
[class*='st-key-grid_'] [data-baseweb="input"]{min-height:0 !important}
[class*='st-key-grid_'] input{padding:0 !important;height:2.2rem !important;font-size:16px !important}
[class*='st-key-grid_'] button{padding:0 !important;min-height:2.2rem !important;line-height:1}
[class*='st-key-ctl_'] [data-testid="stHorizontalBlock"]{flex-wrap:wrap !important}
.kkb{background:#374151;color:#fff;font-size:.6rem;line-height:1.15;text-align:center;border-radius:3px;
height:2.2rem;display:flex;flex-direction:column;justify-content:center}
"""
for _sel in ('[data-testid="stColumn"]', '[data-testid="column"]'):
    CSS += f"[class*='st-key-grid_'] {_sel}{{min-width:0 !important;flex:1 1 0 !important;width:auto !important}}"
    CSS += f"[class*='st-key-ctl_'] {_sel}{{min-width:30% !important;flex:1 1 30% !important}}"
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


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
    css = f"[class*='st-key-{prefix}'] input{{text-align:center;font-weight:700;}}"
    css += "".join(f".st-key-{prefix}{k} input{{background:{v} !important;"
                   f"-webkit-text-fill-color:#111 !important;}}" for k, v in colors.items())
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def cells_text(cells):
    return ", ".join(f"R{r + 1}C{c + 1}" for r, c in sorted(cells))


def level_bar(key):
    """Level picker + progress. Progress lasts for the browser session."""
    done = S.setdefault(f"done_{key}", set())
    S.setdefault(f"lv_{key}", 1)
    L = st.selectbox("Level", range(1, 51), key=f"lv_{key}", format_func=lambda l: (
        f"Level {l} · {TIERS[(l - 1) // 10]}" + (" ✅" if l in done else "")))
    st.progress(len(done) / 50, text=f"{len(done)}/50 levels completed")
    return L, done


def next_level(key):
    S[f"lv_{key}"] = min(50, S[f"lv_{key}"] + 1)


def win(key, L, done, custom=False):
    st.success("🎉 Solved!")
    if not custom:
        done.add(L)
        if L < 50:
            st.button("Next level ▶", on_click=next_level, args=(key,), key=f"next_{key}")


# ───────────────────────────── Sudoku ─────────────────────────────
def sd_load(giv, sol, uniq=True, note=None, custom=False):
    S.sud = {"giv": giv, "sol": sol, "uniq": uniq, "note": note, "custom": custom, "stats": None}
    for r in range(9):
        for c in range(9):
            S[f"sdc_{r}{c}"] = str(giv[r][c]) if giv[r][c] else ""


def sd_level(L):
    e = levels("sudoku")[str(L)]
    grid = lambda s: [[int(s[r * 9 + c]) for c in range(9)] for r in range(9)]
    sd_load(grid(e["p"]), grid(e["s"]))


def sd_reset():
    p = S.sud
    sd_load(p["giv"], p["sol"], p["uniq"], p["note"], p["custom"])


def sd_read():
    g, junk = [[0] * 9 for _ in range(9)], set()
    for r in range(9):
        for c in range(9):
            v, ok = digit(S.get(f"sdc_{r}{c}"))
            g[r][c] = v
            if not ok:
                junk.add((r, c))
    return g, junk


def sd_hint():
    p, (cur, _) = S.sud, sd_read()
    todo = [(r, c) for r in range(9) for c in range(9)
            if not p["giv"][r][c] and cur[r][c] != p["sol"][r][c]]
    if todo:
        r, c = random.choice(todo)
        S[f"sdc_{r}{c}"] = str(p["sol"][r][c])


def sd_solve():
    p = S.sud
    g, stats = [row[:] for row in p["giv"]], {"nodes": 0, "backtracks": 0}
    t = time.perf_counter()
    ok = sd.solve(g, stats)
    p["stats"] = (ok, time.perf_counter() - t, stats)
    if ok:
        for r in range(9):
            for c in range(9):
                S[f"sdc_{r}{c}"] = str(g[r][c])


def sd_custom():
    S.sd_err = None
    try:
        g = sd.parse(S.txt_sd)
    except ValueError as e:
        S.sd_err = str(e)
        return
    bad = sd.conflicts(g)
    if bad:
        S.sd_err = "Those starting numbers break the rules at " + cells_text(bad)
        return
    n = sd.count_solutions([row[:] for row in g])
    if n == 0:
        S.sd_err = "This puzzle has no solution."
        return
    sol = [row[:] for row in g]
    sd.solve(sol)
    sd_load(g, sol, n == 1, None if n == 1 else
            "This puzzle has several solutions, so only rule-breaking entries are flagged.", True)


def tab_sudoku():
    with st.container(key="ctl_sd"):
        L, done = level_bar("sd")
    if S.get("cur_sd") != L:
        sd_level(L)
        S.cur_sd = L
    with st.container(key="ctl_sd2"):
        a, b, c = st.columns(3)
        a.button("💡 Hint", key="b_sd_sd_hint", on_click=sd_hint, use_container_width=True)
        b.button("↩️ Reset", key="b_sd_sd_reset", on_click=sd_reset, use_container_width=True)
        c.button("🤖 AI solve", key="b_sd_sd_solve", on_click=sd_solve, use_container_width=True)

    p = S.sud
    g, junk = sd_read()
    wrong = {(r, c) for r in range(9) for c in range(9)
             if p["uniq"] and g[r][c] and not p["giv"][r][c] and g[r][c] != p["sol"][r][c]}
    bad = {x for x in sd.conflicts(g) if not p["giv"][x[0]][x[1]]} | wrong | junk
    colors = {f"{r}{c}": GREY for r in range(9) for c in range(9) if p["giv"][r][c]}
    colors.update({f"{r}{c}": RED for r, c in bad})
    paint("sdc_", colors)

    if junk:
        st.error("Only the digits 1-9 are allowed: " + cells_text(junk))
    elif bad:
        st.error(f"❌ {len(bad)} mistake(s) (red): {cells_text(bad)}")
    elif all(all(row) for row in g):
        win("sd", L, done, p["custom"])
    else:
        st.info(f"{sum(row.count(0) for row in g)} empty cells left · no mistakes so far "
                "(press Enter or tap away after typing)")
    if p["note"]:
        st.warning(p["note"])
    if p["stats"]:
        ok, t, s = p["stats"]
        st.caption(f"AI {'solved it' if ok else 'found no solution'} in {t:.4f}s · "
                   f"{s['nodes']} search nodes · {s['backtracks']} backtracks (MRV backtracking)")

    with st.container(key="grid_sd"):
        for r in range(9):
            cols = st.columns(9, gap="small")
            for c in range(9):
                cols[c].text_input(f"R{r + 1}C{c + 1}", key=f"sdc_{r}{c}", max_chars=1,
                                   label_visibility="collapsed", disabled=bool(p["giv"][r][c]))

    with st.expander("Enter your own puzzle"):
        st.text_area("9 rows of 9 digits (0 or . = blank)", key="txt_sd", height=200,
                     value="530070000\n600195000\n098000060\n800060003\n400803001\n700020006\n060000280\n000419005\n000080079")
        st.button("Load puzzle", key="b_sd_sd_custom", on_click=sd_custom)
        if S.get("sd_err"):
            st.error(f"Input mistake: {S.sd_err}")


# ──────────────────────────── Minesweeper ────────────────────────────
def ms_level(L):
    e = levels("minesweeper")[str(L)]
    S.ms, S.ms_msg = ms.build(e["n"], e["n"], e["mines"], tuple(e["start"])), None


def ms_click(r, c):
    g = S.ms
    g["hint"], S.ms_msg = None, None
    if S.mode_ms == "🚩 Flag":
        g["flags"] ^= {(r, c)}
    elif (r, c) not in g["flags"]:
        ms.reveal(g, r, c)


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
            S.ms_msg = f"🤖 AI revealed R{r + 1}C{c + 1}: guaranteed safe."
        else:
            g["hint"] = (r, c)
            S.ms_msg = f"💡 R{r + 1}C{c + 1} is guaranteed safe."
    elif mine_c:
        r, c = mine_c[0]
        if step:
            g["flags"].add((r, c))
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
    with st.container(key="ctl_ms"):
        L, done = level_bar("ms")
    if S.get("cur_ms") != L:
        ms_level(L)
        S.cur_ms = L
    with st.container(key="ctl_ms2"):
        a, b, c = st.columns(3)
        a.button("🔄 Restart", key="b_ms_ms_level", on_click=ms_level, args=(L,), use_container_width=True)
        b.button("💡 Hint", key="b_ms_hint", on_click=ms_ai, args=(False,), use_container_width=True)
        c.button("🤖 AI move", key="b_ms_move", on_click=ms_ai, args=(True,), use_container_width=True)
        st.radio("Click action", ["⛏ Reveal", "🚩 Flag"], key="mode_ms", horizontal=True)
        st.toggle("Instant mistake feedback", value=True, key="feedback_ms")

    g = S.ms
    won = ms.won(g)
    show = S.feedback_ms or bool(g["lost"])
    wrong = {f for f in g["flags"] if f not in g["mines"]}
    if g["lost"]:
        st.error(f"💥 Mistake! {cells_text([g['lost']])} was a mine. Tap Restart to try again.")
    elif won:
        win("ms", L, done)
    elif wrong and show:
        st.warning(f"❌ Wrong flag(s) - no mine at {cells_text(wrong)}. Tap them in Flag mode to remove.")
    elif S.get("ms_msg"):
        st.info(S.ms_msg)
    st.caption(f"Mines left to flag: {len(g['mines']) - len(g['flags'])} · "
              "every level can be solved by logic alone")

    with st.container(key="grid_ms"):
        for r in range(g["R"]):
            cols = st.columns(g["C"], gap="small")
            for c in range(g["C"]):
                cols[c].button(ms_label(g, r, c, show), key=f"msc_{r}_{c}", on_click=ms_click,
                               args=(r, c), use_container_width=True,
                               disabled=bool(g["lost"]) or won or (r, c) in g["open"])

    with st.expander("Analyze your own board"):
        txt = st.text_area("Use ? for hidden cells and 0-8 for clues", key="txt_ms", height=150,
                           value="1 ? 2 ? ?\n1 ? ? ? ?\n? ? 1 ? ?\n? ? 0 1 ?\n? 1 ? ? ?")
        if st.button("Analyze board"):
            try:
                b = ms.parse_board(txt)
            except ValueError as e:
                st.error(f"Input mistake: {e}")
                return
            mines, safe, bad = ms.infer(b)
            if bad:
                st.error("Contradictory clues - these numbers can't all be right.")
                return
            st.code("\n".join(" ".join(
                "M" if (r, c) in mines else str(b[r][c]) if b[r][c] is not None
                else "S" if (r, c) in safe else "?" for c in range(len(b[0])))
                for r in range(len(b))))
            st.caption("M = mine, S = safe, ? = cannot be decided by logic alone")


# ───────────────────────── Knights and Knaves ─────────────────────────
def tab_knights():
    with st.container(key="ctl_kk"):
        L, done = level_bar("kk")
        edit = st.toggle("Edit statements (build your own puzzle)", key="edit_kk")
    e = levels("knights")[str(L)]
    people = list(e["s"])
    opts = {kk.label(s): s for s in kk.options(people)}
    st.caption("Knights always tell the truth, Knaves always lie.")
    stm = {}
    for p in people:
        s0 = tuple(e["s"][p])
        if edit:
            lab = st.selectbox(f"{p} says:", list(opts), key=f"kks_{L}_{p}",
                               index=list(opts).index(kk.label(s0)))
            stm[p] = opts[lab]
        else:
            stm[p] = s0
            st.markdown(f"**{p}** says: “{kk.label(s0)}”")

    sols = kk.solve(people, stm)
    st.markdown("**Who is who?**")
    results = []
    for p in people:
        c1, c2 = st.columns([2, 3])
        guess = c1.selectbox(f"{p} is a…", ["?", "Knight", "Knave"], key=f"kkg_{L}_{p}")
        ok = None
        if guess != "?" and sols:
            ok = any(s[p] == (guess == "Knight") for s in sols)
            c2.markdown("✅ Consistent with the statements" if ok
                        else f"❌ Mistake - {p} can't be a {guess}")
        results.append(ok)

    if not sols:
        st.error("These statements contradict each other - nobody could say them, so there is no answer.")
        return
    if len(sols) > 1:
        st.warning(f"This puzzle has {len(sols)} valid answers, so a guess is only marked wrong "
                   "if it appears in none of them.")
    if all(r is True for r in results):
        win("kk", L, done, custom=edit)

    with st.expander("🤖 Show the AI's solution"):
        t = time.perf_counter()
        st.write("**Model checking** (tries all 2ⁿ assignments):",
                 [{p: "Knight" if v else "Knave" for p, v in s.items()} for s in sols])
        proven = kk.resolution(people, stm)
        st.write("**Resolution** (proved from the knowledge base):",
                 {p: "Knight" if v else "Knave" for p, v in proven.items()} or "nothing definite")
        st.caption(f"{time.perf_counter() - t:.4f}s")


# ───────────────────────────── Kakuro ─────────────────────────────
def ka_level(L):
    S.kap = ka.parse(levels("kakuro")[str(L)])
    S.kap["L"] = L
    S.ka_info = None
    ka_reset()


def ka_reset():
    p = S.kap
    for r in range(p["H"]):
        for c in range(p["W"]):
            if p["white"][r][c]:
                S[f"kac_{p['L']}_{r}{c}"] = str(p["giv"].get((r, c), ""))


def ka_read():
    p = S.kap
    g, junk = [[0] * p["W"] for _ in range(p["H"])], set()
    for r in range(p["H"]):
        for c in range(p["W"]):
            if p["white"][r][c]:
                v, ok = digit(S.get(f"kac_{p['L']}_{r}{c}"))
                g[r][c] = v
                if not ok:
                    junk.add((r, c))
    return g, junk


def ka_hint():
    p, (cur, _) = S.kap, ka_read()
    todo = [(r, c) for r in range(p["H"]) for c in range(p["W"]) if p["white"][r][c]
            and (r, c) not in p["giv"] and cur[r][c] != p["sol"][r][c]]
    if todo:
        r, c = random.choice(todo)
        S[f"kac_{p['L']}_{r}{c}"] = str(p["sol"][r][c])


def ka_solve():
    p = S.kap
    t = time.perf_counter()
    sols, nodes, _ = ka.solve(p["runs"], p["giv"], 1)
    S.ka_info = (bool(sols), time.perf_counter() - t, nodes)
    for (r, c), d in (sols[0] if sols else {}).items():
        S[f"kac_{p['L']}_{r}{c}"] = str(d)


def tab_kakuro():
    with st.container(key="ctl_ka"):
        L, done = level_bar("ka")
    if S.get("cur_ka") != L:
        ka_level(L)
        S.cur_ka = L
    with st.container(key="ctl_ka2"):
        a, b, c = st.columns(3)
        a.button("💡 Hint", key="b_ka_ka_hint", on_click=ka_hint, use_container_width=True)
        b.button("↩️ Reset", key="b_ka_ka_reset", on_click=ka_reset, use_container_width=True)
        c.button("🤖 AI solve", key="b_ka_ka_solve", on_click=ka_solve, use_container_width=True)

    p = S.kap
    H, W = p["H"], p["W"]
    g, junk = ka_read()
    errs = ka.bad_runs(g, p["runs"])
    whites = [(r, c) for r in range(H) for c in range(W) if p["white"][r][c]]
    wrong = {x for x in whites if g[x[0]][x[1]] and x not in p["giv"] and g[x[0]][x[1]] != p["sol"][x[0]][x[1]]}
    bad = wrong | junk
    paint("kac_", {**{f"{L}_{r}{c}": GREY for r, c in p["giv"]}, **{f"{L}_{r}{c}": RED for r, c in bad}})

    if junk:
        st.error("Only the digits 1-9 are allowed: " + cells_text(junk))
    elif wrong or errs:
        why = "; ".join(f"{'Row' if p['runs'][i][3] == 'h' else 'Column'} with sum {p['runs'][i][0]} {m}"
                        for i, m in errs[:3])
        st.error(f"❌ Mistake in red: {why or cells_text(wrong)}")
    elif all(g[r][c] for r, c in whites):
        win("ka", L, done)
    else:
        st.info(f"{sum(1 for r, c in whites if not g[r][c])} cells left · no mistakes so far. "
                "Each run adds up to its clue; no digit repeats in a run.")
    if S.get("ka_info"):
        ok, t, n = S.ka_info
        st.caption(f"AI {'solved it' if ok else 'found no solution'} in {t:.4f}s · {n} search nodes "
                   "(constraint propagation + MRV)")

    with st.container(key="grid_ka"):
        for r in range(H):
            cols = st.columns(W, gap="small")
            for c in range(W):
                if p["white"][r][c]:
                    cols[c].text_input(f"R{r + 1}C{c + 1}", key=f"kac_{L}_{r}{c}", max_chars=1,
                                       label_visibility="collapsed", disabled=(r, c) in p["giv"])
                else:
                    cl = p["clues"].get((r, c), {})
                    txt = "<br>".join(([f"↓{cl['v']}"] if "v" in cl else []) +
                                      ([f"→{cl['h']}"] if "h" in cl else []))
                    cols[c].markdown(f"<div class='kkb'>{txt}</div>", unsafe_allow_html=True)
    st.caption(f"Grid {H}×{W}. Dark cells show ↓ the sum below and → the sum to the right. Grey digits are given.")


# ───────────────────────────── Layout ─────────────────────────────
st.title("🧩 AI Puzzle Solver Suite")
with st.sidebar:
    st.header("How the AI works")
    st.markdown(
        "- **Sudoku**: backtracking with MRV (fill the most constrained cell first)\n"
        "- **Minesweeper**: logical inference from clues, including subset reasoning\n"
        "- **Knights & Knaves**: model checking and propositional resolution\n"
        "- **Kakuro**: sum-combination constraint propagation + MRV backtracking\n\n"
        "50 levels per puzzle. Mistakes are highlighted in red as you play.")

t1, t2, t3, t4 = st.tabs(["Sudoku", "Mines", "Knights", "Kakuro"])
with t1:
    tab_sudoku()
with t2:
    tab_minesweeper()
with t3:
    tab_knights()
with t4:
    tab_kakuro()
