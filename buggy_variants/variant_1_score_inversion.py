"""
BUGGY VARIANT 1: Score Inversion Bug

This is a deliberately broken copy of logic_utils.py, used as a test case
for the Glitch Investigator Agent. Do not import this into app.py directly.

Symptom report from a (simulated) player:
"My score keeps going UP when I guess wrong, and DOWN when I win. Something
is backwards."
"""


def parse_guess(raw: str):
    if raw is None:
        return False, None, "Enter a guess."
    if raw == "":
        return False, None, "Enter a guess."
    try:
        if "." in raw:
            value = int(float(raw))
        else:
            value = int(raw)
    except Exception:
        return False, None, "That is not a number."
    return True, value, None


def check_guess(guess, secret):
    if guess == secret:
        return "Win", "🎉 Correct!"
    if guess > secret:
        return "Too High", "📉 Go LOWER!"
    else:
        return "Too Low", "📈 Go HIGHER!"


def update_score(current_score: int, outcome: str, attempt_number: int):
    # BUG: the point/penalty logic has been swapped.
    if outcome == "Win":
        return current_score - 5
    if outcome == "Too High":
        points = 100 - 10 * (attempt_number + 1)
        if points < 10:
            points = 10
        return current_score + points
    if outcome == "Too Low":
        points = 100 - 10 * (attempt_number + 1)
        if points < 10:
            points = 10
        return current_score + points
    return current_score
