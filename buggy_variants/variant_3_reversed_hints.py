"""
BUGGY VARIANT 3: Reversed Hint Direction

This is a deliberately broken copy of logic_utils.py, used as a test case
for the Glitch Investigator Agent. Do not import this into app.py directly.

Symptom report from a (simulated) player:
"The hints are lying to me. It tells me to go higher when my guess was
already too high."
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
    # BUG: the comparison branches were swapped, so the hint text
    # contradicts the actual relationship between guess and secret.
    if guess == secret:
        return "Win", "🎉 Correct!"
    if guess > secret:
        return "Too High", "📈 Go HIGHER!"
    else:
        return "Too Low", "📉 Go LOWER!"


def update_score(current_score: int, outcome: str, attempt_number: int):
    if outcome == "Win":
        points = 100 - 10 * (attempt_number + 1)
        if points < 10:
            points = 10
        return current_score + points
    if outcome == "Too High":
        return current_score - 5
    if outcome == "Too Low":
        return current_score - 5
    return current_score
