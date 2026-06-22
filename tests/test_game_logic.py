import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from logic_utils import check_guess, parse_guess, update_score

def test_guess_too_high():
    outcome, message = check_guess(90, 50)
    assert outcome == "Too High"
    assert "LOWER" in message

def test_guess_too_low():
    outcome, message = check_guess(10, 50)
    assert outcome == "Too Low"
    assert "HIGHER" in message

def test_guess_correct():
    outcome, message = check_guess(50, 50)
    assert outcome == "Win"

def test_parse_valid_guess():
    ok, value, err = parse_guess("42")
    assert ok == True
    assert value == 42

def test_parse_empty_guess():
    ok, value, err = parse_guess("")
    assert ok == False

def test_score_increases_on_win():
    score = update_score(0, "Win", 1)
    assert score > 0
