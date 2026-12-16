# 🧩 AI Puzzle Solver Suite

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

## Deploy free
Push this folder to GitHub, then create an app at https://share.streamlit.io pointing to `app.py`.

## Structure
```
app.py            # Streamlit interface
puzzles/          # solvers: sudoku, minesweeper, knights, kakuro
data/             # the 50 levels per puzzle (JSON)
tools/            # level generator
tests/            # pytest tests
```
