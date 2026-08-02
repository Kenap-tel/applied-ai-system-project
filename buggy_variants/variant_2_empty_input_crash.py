"""
BUGGY VARIANT 2: Silent Crash on Bad Input

This is a deliberately broken copy of logic_utils.py, used as a test case
for the Glitch Investigator Agent. Do not import this into app.py directly.

Symptom report from a (simulated) player:
"The app crashed with a weird error when I accidentally hit submit with
nothing typed in. It didn't show a friendly error message."
"""


def parse_guess(raw: str):
    # BUG: the empty-string guard was removed AND the try/except was
    # narrowed to only wrap the float() path. An empty string now reaches
    # int(""), which raises ValueError uncaught, crashing the app instead
    # of returning a friendly error tuple.
    if raw is None:
        return False, None, "Enter a guess."
    if "." in raw:
        try:
            value = int(float(raw))
        except Exception:
            return False, None, "That is not a number."
    else:
        value = int(raw)  # <-- no guard, no try/except
    return True, value, None


def check_guess(guess, secret):
    if guess == secret:
        return "Win", "🎉 Correct!"
    if guess > secret:
        return "Too High", "📉 Go LOWER!"
    else:
        return "Too Low", "📈 Go HIGHER!"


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
