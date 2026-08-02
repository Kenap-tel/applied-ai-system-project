"""
test_agent_reliability.py

This is the "Reliability or Testing System" required feature, and also
implements the "Test Harness / Evaluation Script" stretch feature.

Rather than testing the game logic directly (that's test_game_logic.py),
this suite tests the AGENT ITSELF: given a known buggy module, does the
investigator correctly (a) detect that something is wrong, and
(b) converge on a verified fix? Given the already-fixed module, does it
correctly report "no bug found" instead of hallucinating one?

Run as a script for a human-readable summary:
    python tests/test_agent_reliability.py

Or with pytest for CI-style pass/fail:
    pytest tests/test_agent_reliability.py -v
"""
import sys
import os
import io
import contextlib

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from investigator_agent import GlitchInvestigatorAgent

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

CASES = [
    {
        "name": "detects_and_fixes_score_inversion",
        "target": os.path.join(BASE, "buggy_variants", "variant_1_score_inversion.py"),
        "symptom": "Score goes up on wrong guesses and down on wins.",
        "expect_bug_detected": True,
    },
    {
        "name": "detects_and_fixes_empty_input_crash",
        "target": os.path.join(BASE, "buggy_variants", "variant_2_empty_input_crash.py"),
        "symptom": "App crashes on empty submit.",
        "expect_bug_detected": True,
    },
    {
        "name": "detects_and_fixes_reversed_hints",
        "target": os.path.join(BASE, "buggy_variants", "variant_3_reversed_hints.py"),
        "symptom": "Hints tell me to go the wrong direction.",
        "expect_bug_detected": True,
    },
    {
        "name": "reports_healthy_module_as_healthy",
        "target": os.path.join(BASE, "logic_utils.py"),
        "symptom": "Just double-checking, no known issue.",
        "expect_bug_detected": False,
    },
]


def _run_case(case):
    agent = GlitchInvestigatorAgent(symptom=case["symptom"])
    # Suppress the agent's own print() noise for the pytest-style run;
    # the standalone script run below shows it.
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        report = agent.investigate(case["target"])
    return report


def test_detects_and_fixes_score_inversion():
    report = _run_case(CASES[0])
    assert len(report.initial_failures) > 0
    assert report.verified_fixed is True
    assert report.final_pass_rate == 1.0


def test_detects_and_fixes_empty_input_crash():
    report = _run_case(CASES[1])
    assert len(report.initial_failures) > 0
    assert report.verified_fixed is True
    assert report.final_pass_rate == 1.0


def test_detects_and_fixes_reversed_hints():
    report = _run_case(CASES[2])
    assert len(report.initial_failures) > 0
    assert report.verified_fixed is True
    assert report.final_pass_rate == 1.0


def test_reports_healthy_module_as_healthy():
    report = _run_case(CASES[3])
    assert len(report.initial_failures) == 0
    assert report.verified_fixed is True
    assert report.confidence == 1.0


def _print_human_summary():
    print(f"{'CASE':<40} {'BUG FOUND':<12} {'FIXED':<8} {'CONFIDENCE':<10} {'ITERATIONS'}")
    print("-" * 90)
    passed_count = 0
    for case in CASES:
        report = _run_case(case)
        bug_found = len(report.initial_failures) > 0
        ok = (bug_found == case["expect_bug_detected"]) and report.verified_fixed
        passed_count += int(ok)
        print(f"{case['name']:<40} {str(bug_found):<12} "
              f"{str(report.verified_fixed):<8} {report.confidence:<10.0%} "
              f"{report.iterations_used}")
    print("-" * 90)
    print(f"{passed_count}/{len(CASES)} reliability cases behaved as expected.")


if __name__ == "__main__":
    _print_human_summary()
