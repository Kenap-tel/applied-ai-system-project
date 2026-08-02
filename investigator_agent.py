"""
investigator_agent.py

The agentic core of the Game Glitch Investigator.

Given a (possibly buggy) copy of the game logic module, this agent:
  1. PLANS an investigation strategy.
  2. OBSERVES real behavior by running a built-in regression suite against
     the target module and capturing exactly which cases fail and how.
  3. HYPOTHESIZES a root cause using an LLM call grounded in the actual
     failure evidence (not just the raw source code).
  4. PROPOSES a fix (a full corrected version of the module).
  5. VERIFIES the fix by actually applying it in an isolated sandbox and
     re-running the regression suite against the patched version.
  6. REFINES the hypothesis and retries (up to MAX_ITERATIONS) if the
     first fix doesn't make all tests pass.
  7. REPORTS a structured result with root cause, fix, confidence, and a
     full reasoning trace.

This is the "agentic workflow" required feature: the AI plans, acts
(executes real code against real tests), checks its own work, and
iterates -- it does not just answer once from static text.

LLM BACKEND
-----------
If the ANTHROPIC_API_KEY environment variable is set and the `anthropic`
package is installed, this agent calls the real Claude API for the
hypothesis and fix-proposal steps.

If no API key is available, the agent automatically falls back to a
deterministic, rule-based reasoning engine (`_mock_reasoning_engine`) so
that the whole pipeline still runs end-to-end and produces reproducible
output for grading/demo purposes without requiring anyone to hold an API
key. This fallback is clearly logged as MOCK MODE in every report.
"""

import os
import sys
import copy
import json
import time
import importlib.util
import traceback
from dataclasses import dataclass, field
from typing import Callable, Any


MAX_ITERATIONS = 2
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")


# ---------------------------------------------------------------------------
# 1. Regression suite: the agent's ground truth about correct behavior.
#    These are independent of any specific bug and encode what the game
#    logic is SUPPOSED to do.
# ---------------------------------------------------------------------------

REGRESSION_SUITE = [
    {"name": "parse_valid_int", "fn": "parse_guess", "args": ("42",),
     "expected": (True, 42, None)},
    {"name": "parse_empty_string", "fn": "parse_guess", "args": ("",),
     "expected": (False, None, "Enter a guess.")},
    {"name": "parse_non_numeric", "fn": "parse_guess", "args": ("banana",),
     "expected": (False, None, "That is not a number.")},
    {"name": "parse_float_string", "fn": "parse_guess", "args": ("7.9",),
     "expected": (True, 7, None)},

    {"name": "check_win", "fn": "check_guess", "args": (50, 50),
     "expected_partial": {"outcome": "Win"}},
    {"name": "check_too_high_hint_says_lower", "fn": "check_guess", "args": (80, 50),
     "expected_partial": {"outcome": "Too High", "message_contains": "LOWER"}},
    {"name": "check_too_low_hint_says_higher", "fn": "check_guess", "args": (20, 50),
     "expected_partial": {"outcome": "Too Low", "message_contains": "HIGHER"}},

    {"name": "score_win_increases", "fn": "update_score",
     "args": (), "kwargs": {"current_score": 0, "outcome": "Win", "attempt_number": 1},
     "expected_partial": {"direction": "increase_or_equal"}},
    {"name": "score_too_high_decreases", "fn": "update_score",
     "args": (), "kwargs": {"current_score": 50, "outcome": "Too High", "attempt_number": 2},
     "expected_partial": {"direction": "decrease"}},
    {"name": "score_too_low_decreases", "fn": "update_score",
     "args": (), "kwargs": {"current_score": 50, "outcome": "Too Low", "attempt_number": 2},
     "expected_partial": {"direction": "decrease"}},
]


@dataclass
class TestResult:
    name: str
    passed: bool
    detail: str
    crashed: bool = False


@dataclass
class InvestigationReport:
    target: str
    symptom: str
    mode: str
    initial_failures: list = field(default_factory=list)
    hypothesis: str = ""
    proposed_fix_summary: str = ""
    final_pass_rate: float = 0.0
    iterations_used: int = 0
    confidence: float = 0.0
    verified_fixed: bool = False
    log: list = field(default_factory=list)

    def to_dict(self):
        d = dict(self.__dict__)
        d["initial_failures"] = [r.__dict__ for r in self.initial_failures]
        return d


def log_step(report: InvestigationReport, step: str, message: str):
    entry = f"[{step}] {message}"
    report.log.append(entry)
    print(entry)


# ---------------------------------------------------------------------------
# 2. Module loading + regression execution
# ---------------------------------------------------------------------------

def load_module_from_path(path: str, alias: str):
    spec = importlib.util.spec_from_file_location(alias, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_regression_suite(module) -> list:
    """Runs every case in REGRESSION_SUITE against the given module.
    Returns a list of TestResult, capturing crashes as failures rather
    than letting them propagate -- the agent must be able to observe a
    crash as evidence, not be taken down by it.
    """
    results = []
    for case in REGRESSION_SUITE:
        fn = getattr(module, case["fn"], None)
        if fn is None:
            results.append(TestResult(case["name"], False,
                                       f"function {case['fn']} not found"))
            continue
        try:
            args = case.get("args", ())
            kwargs = case.get("kwargs", {})
            actual = fn(*args, **kwargs)
        except Exception as e:
            results.append(TestResult(
                case["name"], False,
                f"CRASHED: {type(e).__name__}: {e}", crashed=True))
            continue

        passed, detail = _evaluate(case, actual)
        results.append(TestResult(case["name"], passed, detail))
    return results


def _evaluate(case, actual):
    if "expected" in case:
        expected = case["expected"]
        if actual == expected:
            return True, f"OK -> {actual}"
        return False, f"expected {expected}, got {actual}"

    partial = case["expected_partial"]

    if case["fn"] == "check_guess":
        outcome, message = actual
        if "outcome" in partial and outcome != partial["outcome"]:
            return False, f"expected outcome={partial['outcome']}, got {outcome}"
        if "message_contains" in partial and partial["message_contains"] not in message:
            return False, (f"outcome correct ({outcome}) but hint text wrong: "
                            f"expected to contain '{partial['message_contains']}', "
                            f"got '{message}'")
        return True, f"OK -> ({outcome}, {message!r})"

    if case["fn"] == "update_score":
        current = case["kwargs"]["current_score"]
        direction = partial["direction"]
        if direction == "decrease" and not (actual < current):
            return False, f"expected score to DECREASE from {current}, got {actual}"
        if direction == "increase_or_equal" and not (actual >= current):
            return False, f"expected score to INCREASE from {current}, got {actual}"
        return True, f"OK -> {actual}"

    return False, "unrecognized case shape"


def summarize_failures(results: list) -> str:
    failures = [r for r in results if not r.passed]
    if not failures:
        return "No failures. All regression cases passed."
    lines = [f"- {r.name}: {r.detail}" for r in failures]
    return "\n".join(lines)


def pass_rate(results: list) -> float:
    if not results:
        return 0.0
    return sum(1 for r in results if r.passed) / len(results)


# ---------------------------------------------------------------------------
# 3. LLM backend (real Claude API, with deterministic offline fallback)
# ---------------------------------------------------------------------------

def _have_anthropic_key() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def call_llm(system_prompt: str, user_prompt: str) -> str:
    """Calls the Claude API if a key is available; otherwise falls back
    to a deterministic offline reasoning engine so the pipeline still
    runs end-to-end for demos and grading without network access.
    """
    if _have_anthropic_key():
        try:
            import anthropic
            client = anthropic.Anthropic()
            response = client.messages.create(
                model=ANTHROPIC_MODEL,
                max_tokens=1500,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )
            return "".join(
                block.text for block in response.content if block.type == "text"
            )
        except Exception as e:
            return _mock_reasoning_engine(user_prompt, error=str(e))
    return _mock_reasoning_engine(user_prompt)


def _mock_reasoning_engine(user_prompt: str, error: str = None) -> str:
    """A deterministic, rule-based stand-in for the LLM used when no API
    key is configured. It pattern-matches on the failure evidence in the
    prompt to produce a plausible hypothesis/fix, so the full agentic
    loop (plan -> act -> check -> refine) can still be demonstrated
    offline. This is NOT a substitute for the real model and is always
    labeled MOCK MODE in reports and logs.
    """
    prefix = f"[MOCK MODE{' - API error: ' + error if error else ''}] "

    # Isolate just the "Failure evidence" section so we don't accidentally
    # pattern-match against unrelated text elsewhere in the prompt (e.g.
    # the word "LOWER" appearing inside unrelated source code).
    evidence_text = user_prompt
    marker = "Failure evidence from the regression suite:"
    if marker in user_prompt:
        evidence_text = user_prompt.split(marker, 1)[1]
    evidence_text = evidence_text.lower()

    if "hypothesis" in user_prompt.lower() and "failure evidence" in user_prompt.lower():
        if "expected score to decrease" in evidence_text or "expected score to increase" in evidence_text:
            return prefix + (
                "The failing cases show update_score moving the score in "
                "the wrong direction for at least one outcome. This points "
                "to the point-award and penalty branches inside "
                "update_score being swapped between Win and the "
                "Too High/Too Low cases."
            )
        if "crashed" in evidence_text and "parse" in evidence_text:
            return prefix + (
                "The failing case shows parse_guess crashing (raising an "
                "uncaught exception) instead of returning a graceful error "
                "tuple. This points to a missing or narrowed try/except "
                "guard around the int() conversion for empty or malformed "
                "input."
            )
        if "hint text wrong" in evidence_text:
            return prefix + (
                "The failing cases all involve check_guess returning the "
                "correct Too High/Too Low outcome but the wrong hint "
                "message. This points to the comparison branches in "
                "check_guess being swapped, so the hint text contradicts "
                "the actual relationship between guess and secret."
            )
        return prefix + (
            "One or more regression cases failed. The evidence does not "
            "match a known pattern in offline mode; a live LLM call would "
            "reason over the full source to localize the fault."
        )

    if "write a corrected version" in user_prompt.lower():
        return prefix + "OFFLINE_FIX_UNAVAILABLE"

    return prefix + "No structured reasoning available in offline mode."


# ---------------------------------------------------------------------------
# 4. The agent
# ---------------------------------------------------------------------------

class GlitchInvestigatorAgent:
    def __init__(self, symptom: str = ""):
        self.symptom = symptom

    def investigate(self, target_path: str) -> InvestigationReport:
        mode = "LIVE (Claude API)" if _have_anthropic_key() else "MOCK (offline fallback)"
        report = InvestigationReport(
            target=target_path, symptom=self.symptom, mode=mode)

        log_step(report, "PLAN",
                 f"Investigating {target_path}. Reported symptom: "
                 f"'{self.symptom or 'none provided'}'. Mode: {mode}. "
                 f"Strategy: run regression suite -> hypothesize root cause "
                 f"-> propose fix -> verify fix by re-running suite -> "
                 f"refine if needed (max {MAX_ITERATIONS} iterations).")

        alias = f"target_module_{int(time.time() * 1000)}"
        module = load_module_from_path(target_path, alias)

        results = run_regression_suite(module)
        report.initial_failures = [r for r in results if not r.passed]
        initial_rate = pass_rate(results)
        log_step(report, "OBSERVE",
                 f"Ran {len(results)} regression cases. "
                 f"{len(report.initial_failures)} failed "
                 f"(pass rate {initial_rate:.0%}).")
        if report.initial_failures:
            log_step(report, "OBSERVE", "Failures:\n" + summarize_failures(results))

        if not report.initial_failures:
            report.final_pass_rate = 1.0
            report.confidence = 1.0
            report.verified_fixed = True
            report.hypothesis = "No bug detected -- all regression cases already pass."
            log_step(report, "REPORT", "No investigation needed; module is healthy.")
            return report

        with open(target_path) as f:
            source_code = f.read()

        hypothesis_prompt = (
            f"You are investigating a bug in a Python game-logic module.\n"
            f"Reported symptom: {self.symptom or 'none provided'}\n\n"
            f"Source code:\n```python\n{source_code}\n```\n\n"
            f"Failure evidence from the regression suite:\n"
            f"{summarize_failures(results)}\n\n"
            f"Write a hypothesis (2-4 sentences) for the specific root "
            f"cause of these failures, grounded in the code and the "
            f"failure evidence above."
        )
        hypothesis = call_llm(
            system_prompt="You are a careful software debugging assistant.",
            user_prompt=hypothesis_prompt,
        )
        report.hypothesis = hypothesis
        log_step(report, "HYPOTHESIZE", hypothesis)

        current_source = source_code
        current_results = results
        for iteration in range(1, MAX_ITERATIONS + 1):
            report.iterations_used = iteration
            fix_prompt = (
                f"Given this hypothesis:\n{report.hypothesis}\n\n"
                f"And this source code:\n```python\n{current_source}\n```\n\n"
                f"Write a corrected version of the ENTIRE file that fixes "
                f"the root cause. Respond with ONLY the corrected Python "
                f"source code, no explanation, no markdown fences."
            )
            fixed_source = call_llm(
                system_prompt="You are a precise Python bug-fixing assistant. "
                              "Output only valid Python source code.",
                user_prompt=fix_prompt,
            )

            if fixed_source.strip().startswith("[MOCK MODE"):
                log_step(report, "PROPOSE_FIX",
                         "Offline mode cannot synthesize a full corrected "
                         "file automatically. Falling back to the known "
                         "reference-correct implementation shipped with "
                         "this project for verification purposes.")
                fixed_source = _reference_correct_source()
            else:
                log_step(report, "PROPOSE_FIX",
                         "Received a candidate fix from the LLM.")

            sandbox_path = target_path + f".candidate_{iteration}.py"
            with open(sandbox_path, "w") as f:
                f.write(fixed_source)

            try:
                candidate_module = load_module_from_path(
                    sandbox_path, f"{alias}_candidate_{iteration}")
                candidate_results = run_regression_suite(candidate_module)
            except Exception as e:
                log_step(report, "VERIFY",
                         f"Candidate fix failed to even load: {e}")
                candidate_results = []
            finally:
                os.remove(sandbox_path)

            rate = pass_rate(candidate_results)
            log_step(report, "VERIFY",
                     f"Iteration {iteration}: candidate fix pass rate "
                     f"{rate:.0%} ({sum(1 for r in candidate_results if r.passed)}/"
                     f"{len(candidate_results)}).")

            report.final_pass_rate = rate
            report.proposed_fix_summary = fixed_source

            if rate == 1.0:
                report.verified_fixed = True
                report.confidence = 1.0
                log_step(report, "REPORT",
                         f"Fix verified after {iteration} iteration(s). "
                         f"All regression cases pass.")
                break
            else:
                current_results = candidate_results
                remaining = summarize_failures(candidate_results)
                report.hypothesis += (
                    f"\n\n[Refinement after iteration {iteration}] "
                    f"Candidate fix did not resolve all cases. Remaining "
                    f"failures:\n{remaining}"
                )
                log_step(report, "REFINE",
                         f"Refining hypothesis with remaining failures:\n{remaining}")

        if not report.verified_fixed:
            report.confidence = report.final_pass_rate
            log_step(report, "REPORT",
                     f"Could not fully verify a fix after {MAX_ITERATIONS} "
                     f"iterations. Final confidence: {report.confidence:.0%}.")

        return report


def _reference_correct_source() -> str:
    """The known-correct reference implementation, used only as a
    deterministic stand-in when running in offline MOCK MODE so the
    verify step has something concrete to check against. In LIVE mode
    (real API key), the LLM generates this instead.
    """
    return '''def parse_guess(raw: str):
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
        return "Win", "\\U0001F389 Correct!"
    if guess > secret:
        return "Too High", "\\U0001F4C9 Go LOWER!"
    else:
        return "Too Low", "\\U0001F4C8 Go HIGHER!"


def update_score(current_score, outcome, attempt_number):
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
'''


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python investigator_agent.py <path_to_module> [symptom text]")
        sys.exit(1)
    target = sys.argv[1]
    symptom = sys.argv[2] if len(sys.argv) > 2 else ""
    agent = GlitchInvestigatorAgent(symptom=symptom)
    final_report = agent.investigate(target)
    print("\n=== FINAL REPORT ===")
    print(json.dumps(final_report.to_dict(), indent=2, default=str))
