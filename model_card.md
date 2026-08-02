# Model Card: Game Glitch Investigator Agent

This document contains the required reflection on limitations, misuse
potential, testing surprises, and AI collaboration for the Game Glitch
Investigator Agent, as required by the final project rubric.

## What This System Is

An agentic system that investigates bugs in a small Python game-logic
module (`logic_utils.py`, used by the Streamlit game in `app.py`). Given
a target file and an optional symptom description, the agent plans an
investigation, runs a built-in regression suite to gather real evidence,
uses an LLM (or a deterministic offline fallback) to hypothesize a root
cause, proposes a fix, verifies the fix by re-running the regression
suite against it in a sandbox, and refines its hypothesis if the first
fix doesn't fully resolve the failures.

## Limitations and Biases

- **Narrow domain.** The regression suite in `investigator_agent.py`
  only knows about `parse_guess`, `check_guess`, and `update_score`. The
  agent cannot investigate bugs in code it has no test cases for — it
  isn't a general-purpose debugger, it's scoped to this specific game's
  logic layer.
- **Test-suite-shaped blind spot.** The agent can only detect a bug if
  the regression suite actually exercises the broken behavior. A bug
  that happens to satisfy all ten regression cases but breaks in some
  untested scenario would be invisible to it. This is a real limitation
  of any test-driven debugging approach, not unique to AI.
- **Offline mode is a stand-in, not a real reasoner.** When no
  `ANTHROPIC_API_KEY` is set, hypothesis and fix generation fall back to
  a small set of hard-coded pattern matches (see
  `_mock_reasoning_engine` in `investigator_agent.py`). This mode exists
  so the whole pipeline is reproducible without an API key, but it only
  "recognizes" the three bug categories it was written to recognize. It
  would not generalize to a genuinely novel bug the way a real LLM call
  should.
- **Single-file scope per run.** The agent investigates one file at a
  time; it doesn't reason across multiple interacting modules or trace
  a bug's origin back through `app.py`'s calling code.

## Could This Be Misused?

The direct misuse surface here is small — it's a debugging tool for a
toy guessing game. But the pattern it demonstrates (an agent that reads
code, forms a hypothesis, and rewrites source files based on its own
judgment) generalizes to more sensitive contexts, so it's worth naming
the guardrails that matter even at this scale:

- **The agent never overwrites the original file.** Fixes are written
  to a throwaway sandbox path (`<target>.candidate_N.py`) and deleted
  after verification, whether or not the fix succeeded. A human decides
  whether to apply the change to the real file.
- **All verification is against a fixed, human-authored regression
  suite** — the agent can't move the goalposts by editing its own tests
  to make a broken fix look like it passed.
- If this pattern were extended to production code, the same
  architecture would need much stronger sandboxing (no filesystem
  write access outside a truly isolated environment) and mandatory
  human review before any generated fix reached real users. As-is, the
  scope is deliberately small enough that this isn't yet a serious risk.

## What Surprised Me While Testing

The most useful surprise was building the offline "mock mode" and
immediately catching a bug in my own pattern-matching logic: the first
version of `_mock_reasoning_engine` searched for keywords like "lower"
and "higher" across the *entire* prompt, which includes the full source
code of the file being investigated. Since the source code for the
score-inversion bug still contained the string `"Go LOWER!"` inside
`check_guess` (that function wasn't the buggy one), the mock reasoner
matched on unrelated text and produced a hypothesis about the wrong
function entirely. Running the agent against all three variants and
checking each hypothesis against ground truth caught this immediately —
which is a good demonstration of why the reliability harness
(`tests/test_agent_reliability.py`) matters: it's not just testing the
game logic, it's testing whether the agent's own reasoning holds up
under real, distinguishable failure conditions.

I was also glad to see that the "healthy module" control case (Case 4)
correctly reported no bug rather than hallucinating one — an agent that
always claims to find something wrong isn't actually useful.

## AI Collaboration During This Project

I used Claude to help design and build this project.

**A helpful suggestion:** When designing the regression suite, my
initial instinct was to write test cases against exact expected
return-value tuples for everything, including `update_score`. Claude
pointed out that hard-coding exact expected scores (e.g. asserting
`update_score(...) == 85`) would make the suite brittle to legitimate
future tuning of the scoring formula, and suggested testing the
*direction* of the score change (increase vs. decrease) instead for the
scoring cases, while keeping exact-match assertions for the
parsing/hint-text cases where exact values genuinely matter. This made
the reliability harness more robust without weakening what it actually
checks.

**A flawed suggestion I had to catch and fix:** The first version of the
offline mock reasoning engine (used when no API key is present) checked
for keywords like `"lower"` and `"higher"` anywhere in the LLM prompt to
guess which bug category applied. As described above, this produced an
incorrect hypothesis for the score-inversion case, because those words
also appeared in unrelated source code included earlier in the same
prompt. I caught this by actually running the agent against all three
buggy variants and manually checking each hypothesis against the true
root cause, rather than assuming the code was correct because it ran
without errors. The fix was to isolate pattern-matching to only the
"Failure evidence" section of the prompt rather than the whole prompt
text. This is a good example of why testing against real inputs, not
just successful execution, matters when working with AI-assisted code.

## Testing Summary

See `README.md` for full reproducible execution evidence. In short:

- 6/6 original game-logic tests pass (`tests/test_game_logic.py`).
- 4/4 agent reliability cases behave as expected
  (`tests/test_agent_reliability.py`): the agent correctly detects and
  verifiably fixes all three injected bugs, and correctly reports no bug
  on the already-fixed module.
- All three bug hypotheses matched the true root cause after the
  pattern-matching fix described above.
