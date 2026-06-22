# 🎮 Game Glitch Investigator

A buggy AI-generated number guessing game that I debugged and fixed as part of CodePath AI110 Project 1.

## 🐛 Bugs Found and Fixed

1. **Attempts counter started at 4 instead of 8** — fixed by initializing `attempts` to `0` instead of `1`
2. **Hints were backwards** — fixed by swapping the messages in `check_guess` so "Go LOWER!" shows when guess is too high
3. **Secret number converted to string on even attempts** — fixed by removing the string conversion logic that broke comparisons

## 🔧 Refactoring

Moved core game logic (`check_guess`, `parse_guess`, `update_score`) from `app.py` into `logic_utils.py` for cleaner separation of concerns.

## ✅ Tests

Run automated tests with:
```bash
pytest tests/test_game_logic.py -v
```

All 6 tests pass covering hint logic, guess parsing, and score updates.

## 🚀 How to Run

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```