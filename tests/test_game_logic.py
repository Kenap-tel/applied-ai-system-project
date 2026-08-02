"""
Original test suite from the Module 1-3 project.
Covers guess parsing, hint logic, and score updates.
Run with: pytest tests/test_game_logic.py -v
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from logic_utils import parse_guess, check_guess, update_score


def test_parse_guess_valid_integer():
    ok, value, err = parse_guess("42")
    assert ok is True
    assert value == 42
    assert err is None


def test_parse_guess_empty_string():
    ok, value, err = parse_guess("")
    assert ok is False
    assert err == "Enter a guess."


def test_parse_guess_non_numeric():
    ok, value, err = parse_guess("banana")
    assert ok is False
    assert err == "That is not a number."


def test_check_guess_too_high_says_go_lower():
    outcome, message = check_guess(80, 50)
    assert outcome == "Too High"
    assert "LOWER" in message


def test_check_guess_too_low_says_go_higher():
    outcome, message = check_guess(20, 50)
    assert outcome == "Too Low"
    assert "HIGHER" in message


def test_update_score_win_awards_points():
    score = update_score(current_score=0, outcome="Win", attempt_number=1)
    assert score > 0
