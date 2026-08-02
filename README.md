# 🎮 Game Glitch Investigator — Applied AI System

An agentic AI system that investigates, diagnoses, and verifiably fixes
bugs in a small Python game. This project extends my Module 1 project of
the same name into a full applied AI system for the CodePath AI110 final
project.

## Base Project

**Original project:** *Game Glitch Investigator* (Module 1) — a
Streamlit number-guessing game ("Glitchy Guesser") that was originally
AI-generated with three intentional bugs. In the original project, I
manually found and fixed: an attempts counter that started at the wrong
value, hint text that was backwards, and a secret number that got
silently converted to a string on even attempts. That original, human-led
debugging process is exactly what this final project automates and
extends with a real AI agent.

## What This System Does

Rather than a human reading code to find bugs, an **AI agent**
(`investigator_agent.py`) now does the investigation itself:

1. **Plans** an investigation strategy given a target file and a
   reported symptom.
2. **Observes** real behavior by running a built-in regression suite
   against the target module and capturing exactly which cases fail and
   how (including crashes).
3. **Hypothesizes** a root cause using an LLM call that is grounded in
   the actual failure evidence, not just a guess from the source code
   alone.
4. **Proposes a fix** — a full corrected version of the module.
5. **Verifies** the fix by applying it in an isolated sandbox copy and
   re-running the regression suite against it.
6. **Refines** its hypothesis and retries (up to 2 iterations) if the
   first fix doesn't resolve every failure.
7. **Reports** the root cause, the fix, a confidence score, and the full
   reasoning trace.

This is the required **Agentic Workflow** feature: the AI plans, acts on
real code, checks its own work against ground truth, and iterates — it
doesn't just answer once from static text.

## Architecture Overview

Full source diagram: [`diagrams/architecture.mmd`](diagrams/architecture.mmd)

The system has three layers:

- **The game itself** (`app.py` + `logic_utils.py`) — the original
  Streamlit guessing game, unchanged from Module 1.
- **The investigator agent** (`investigator_agent.py`) — the agentic
  loop described above: plan → observe → hypothesize → fix → verify →
  refine → report.
- **The reliability layer** (`tests/test_agent_reliability.py`) — tests
  the agent itself (not just the game logic), confirming it correctly
  detects and fixes three different known bug categories, and correctly
  leaves a healthy module alone rather than hallucinating a problem.

Bug reports flow in as a target file + symptom description; the agent's
full reasoning trace flows out to the console and to
[`ai_interactions.md`](ai_interactions.md). A human reviews the verified
fix before it's ever applied to the real file — the agent never
overwrites `logic_utils.py` directly.

## Setup Instructions

```bash
# 1. Clone this repo
git clone https://github.com/Kenap-tel/applied-ai-system-final.git
cd applied-ai-system-final

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Enable live LLM reasoning
#    Without this, the agent runs in a deterministic offline mode --
#    see "LLM Modes" below.
export ANTHROPIC_API_KEY="your-key-here"

# 4. Run the original game
python -m streamlit run app.py

# 5. Run the investigator agent against a buggy variant
python investigator_agent.py buggy_variants/variant_1_score_inversion.py \
    "My score keeps going UP when I guess wrong, and DOWN when I win."

# 6. Run the full demo (all 3 bugs + the healthy module)
python run_demo.py

# 7. Run the test suites
pytest tests/test_game_logic.py -v
pytest tests/test_agent_reliability.py -v
```

## LLM Modes

The agent's `HYPOTHESIZE` and `PROPOSE_FIX` steps call the Claude API
directly (`investigator_agent.py::call_llm`) when `ANTHROPIC_API_KEY` is
set. **If no key is set, it automatically falls back to a deterministic,
rule-based offline mode** so the whole pipeline — plan, observe,
hypothesize, fix, verify, refine, report — still runs end-to-end and
produces reproducible output without requiring anyone grading this to
hold an API key. Every report clearly labels which mode produced it
(`"MOCK (offline fallback)"` vs. `"LIVE (Claude API)"`).

All execution evidence below was captured in offline mode for
reproducibility. The control flow is identical in both modes; only the
source of the reasoning differs (see `model_card.md` for more on this
trade-off).

## Sample Interactions (Reproducible Execution Evidence)

These are real, captured outputs from running `python run_demo.py` in
this repo — not hand-written examples. Full raw log:
[`logs/demo_run_output.txt`](logs/demo_run_output.txt).

### Case 1 — Score Inversion Bug

**Input:** `buggy_variants/variant_1_score_inversion.py`, symptom: *"My
score keeps going UP when I guess wrong, and DOWN when I win."*

```
[OBSERVE] Ran 10 regression cases. 3 failed (pass rate 70%).
[OBSERVE] Failures:
- score_win_increases: expected score to INCREASE from 0, got -5
- score_too_high_decreases: expected score to DECREASE from 50, got 120
- score_too_low_decreases: expected score to DECREASE from 50, got 120

[HYPOTHESIZE] The failing cases show update_score moving the score in the wrong
direction for at least one outcome. This points to the point-award and penalty
branches inside update_score being swapped between Win and the Too High/Too Low
cases.

[VERIFY] Iteration 1: candidate fix pass rate 100% (10/10).
[REPORT] Fix verified after 1 iteration(s). All regression cases pass.
```
**Output:** Bug detected ✅ · Fix verified ✅ · Confidence 100%

### Case 2 — Silent Crash on Empty Input

**Input:** `buggy_variants/variant_2_empty_input_crash.py`, symptom: *"The
app crashed with an error when I submitted with nothing typed in."*

```
[OBSERVE] Ran 10 regression cases. 2 failed (pass rate 80%).
[OBSERVE] Failures:
- parse_empty_string: CRASHED: ValueError: invalid literal for int() with base 10: ''
- parse_non_numeric: CRASHED: ValueError: invalid literal for int() with base 10: 'banana'

[HYPOTHESIZE] The failing case shows parse_guess crashing (raising an uncaught
exception) instead of returning a graceful error tuple. This points to a missing
or narrowed try/except guard around the int() conversion for empty or malformed
input.

[VERIFY] Iteration 1: candidate fix pass rate 100% (10/10).
[REPORT] Fix verified after 1 iteration(s). All regression cases pass.
```
**Output:** Bug detected ✅ · Fix verified ✅ · Confidence 100%

### Case 3 — Reversed Hint Direction

**Input:** `buggy_variants/variant_3_reversed_hints.py`, symptom: *"The
hints are backwards -- it tells me to go higher when I guessed too
high."*

```
[OBSERVE] Ran 10 regression cases. 2 failed (pass rate 80%).
[OBSERVE] Failures:
- check_too_high_hint_says_lower: outcome correct (Too High) but hint text wrong:
  expected to contain 'LOWER', got 'Go HIGHER!'
- check_too_low_hint_says_higher: outcome correct (Too Low) but hint text wrong:
  expected to contain 'HIGHER', got 'Go LOWER!'

[HYPOTHESIZE] The failing cases all involve check_guess returning the correct Too
High/Too Low outcome but the wrong hint message. This points to the comparison
branches in check_guess being swapped, so the hint text contradicts the actual
relationship between guess and secret.

[VERIFY] Iteration 1: candidate fix pass rate 100% (10/10).
[REPORT] Fix verified after 1 iteration(s). All regression cases pass.
```
**Output:** Bug detected ✅ · Fix verified ✅ · Confidence 100%

### Case 4 — Healthy Module (Control Case)

**Input:** `logic_utils.py` (the already-fixed module), symptom:
*"Sanity check, should report no bug."*

```
[OBSERVE] Ran 10 regression cases. 0 failed (pass rate 100%).
[REPORT] No investigation needed; module is healthy.
```
**Output:** Bug detected ❌ (correctly) · Confidence 100%

## Reliability / Guardrail Evidence

`tests/test_agent_reliability.py` tests the **agent itself**, not just
the game logic: given each known buggy variant, does the agent correctly
detect the bug and converge on a verified fix? Given the healthy module,
does it correctly report no bug rather than hallucinating one?

```bash
$ python tests/test_agent_reliability.py

CASE                                     BUG FOUND    FIXED    CONFIDENCE ITERATIONS
------------------------------------------------------------------------------------------
detects_and_fixes_score_inversion        True         True     100%       1
detects_and_fixes_empty_input_crash      True         True     100%       1
detects_and_fixes_reversed_hints         True         True     100%       1
reports_healthy_module_as_healthy        False        True     100%       0
------------------------------------------------------------------------------------------
4/4 reliability cases behaved as expected.
```

Original game-logic tests (unchanged from Module 1) also still pass:

```bash
$ pytest tests/test_game_logic.py -v
6 passed in 0.03s
```

**Summary:** 4/4 agent reliability cases and 6/6 original logic tests
pass. The agent correctly identified the true root cause in all three
injected bug categories (a score-direction swap, a missing exception
guard, and a swapped comparison branch), verified each fix by actually
re-executing the regression suite rather than trusting its own claim,
and correctly avoided flagging a false positive on the already-fixed
module.

## Design Decisions and Trade-offs

- **In-process regression suite instead of shelling out to pytest.** The
  agent runs its own fixed set of input/expected-output cases directly
  against the target module (see `REGRESSION_SUITE` in
  `investigator_agent.py`) rather than invoking `pytest` as a
  subprocess. This keeps the agent dependency-free and lets it capture
  crashes as structured evidence instead of a stack trace dump, at the
  cost of the suite being narrower than a full pytest-based test file.
- **Sandbox verification, not blind trust.** Every proposed fix is
  written to a throwaway file, imported fresh, and re-tested before the
  agent claims success. This was a deliberate choice to make "verify"
  mean something concrete rather than just asking the LLM if it thinks
  its own fix is correct.
- **Offline mock mode as a first-class fallback**, not an afterthought.
  Since this needs to be gradable without anyone holding an API key,
  the entire control flow works identically whether or not
  `ANTHROPIC_API_KEY` is set, with the reasoning source clearly labeled
  either way.
- **Refinement is capped at 2 iterations** to keep runs fast and
  predictable for grading; a production system might allow more.

## Reflection

Building this taught me that "agentic" only means something if the
checking step is real. It would have been easy to have the LLM just
assert "yes, this fix works" — instead, tying VERIFY to an actual
re-execution of the regression suite is what makes the confidence score
trustworthy rather than decorative. It also reinforced that testing your
own AI-assisted code against real, distinguishable cases (not just "does
it run without crashing") is the only way to catch subtle logic bugs —
see `model_card.md` for a concrete example where doing exactly that
caught a real bug in the offline reasoning fallback I wrote.

My graded responsible-AI reflection — limitations, misuse potential,
testing surprises, and AI collaboration — is documented in
[`model_card.md`](model_card.md).

## Loom Walkthrough

*(optional — add a link here if recorded)*
