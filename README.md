# 🧩 AI Puzzle Solver Suite

## ▶️ [Play it in your browser](https://karenmjf1005-stack.github.io/EED470-ai-puzzle-suite-/)

Sudoku, Minesweeper, Knights & Knaves and Kakuro, 50 levels each. Runs entirely in the browser
(works on phones); nothing to install. *First load takes 10-20 seconds.*


An interactive Streamlit app with four puzzles, each solved by a classic AI technique. You can play
yourself (mistakes are highlighted instantly), ask for hints, or let the AI solve it.

| Puzzle | AI technique | Mistake feedback |
|---|---|---|
| Sudoku | MRV backtracking | Wrong or rule-breaking cells turn red |
| Minesweeper | Logical inference (subset reasoning) | Wrong flags marked ❌, mines shown on loss |
| Knights & Knaves | Model checking + resolution | Each guess marked ✅ / ❌ |
| Kakuro | Sum-combination propagation + MRV backtracking | Wrong cells and broken runs turn red |

## Levels
Each puzzle has 50 levels (Beginner → Expert), pre-generated into `data/*.json`, so they load instantly.
Kakuro grows from 4×4 to 8×10 and every level has a unique solution; Minesweeper levels never need guessing.
Regenerate with `python tools/make_levels.py <sudoku|minesweeper|knights|kakuro>`. The layout works on phones; level progress lasts for the browser session.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Run the tests
```bash
python -m pytest
```

## Publish the playable site (GitHub Pages)
`index.html` runs the Streamlit app directly in the browser with [stlite](https://github.com/whitphx/stlite), so no server is needed.
1. Push everything to GitHub (keep `index.html` and `.nojekyll` in the repo root).
2. Repo **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `(root)` → Save**.
3. After a minute the game is live at `https://<your-username>.github.io/<repo-name>/`. Put that link in the README above.

Chrome, Edge and Safari are recommended. To preview locally: `python -m http.server`, then open http://localhost:8000.

Alternative with a real server: deploy `app.py` at https://share.streamlit.io.

## Structure
```
index.html        # runs app.py in the browser (GitHub Pages)
app.py            # Streamlit interface
puzzles/          # solvers: sudoku, minesweeper, knights, kakuro
data/             # the 50 levels per puzzle (JSON)
tools/            # level generator
tests/            # pytest tests
```
