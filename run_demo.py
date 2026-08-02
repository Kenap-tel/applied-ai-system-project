"""
run_demo.py

Convenience entry point: runs the Glitch Investigator Agent against all
three buggy variants plus the healthy module, and prints the full
investigation trace for each. This is what generates the
"reproducible execution evidence" referenced in README.md.

Usage:
    python run_demo.py
"""
import os
from investigator_agent import GlitchInvestigatorAgent

BASE = os.path.dirname(os.path.abspath(__file__))

DEMO_CASES = [
    {
        "target": os.path.join(BASE, "buggy_variants", "variant_1_score_inversion.py"),
        "symptom": "My score keeps going UP when I guess wrong, and DOWN when I win.",
    },
    {
        "target": os.path.join(BASE, "buggy_variants", "variant_2_empty_input_crash.py"),
        "symptom": "The app crashed with an error when I submitted with nothing typed in.",
    },
    {
        "target": os.path.join(BASE, "buggy_variants", "variant_3_reversed_hints.py"),
        "symptom": "The hints are backwards -- it tells me to go higher when I guessed too high.",
    },
    {
        "target": os.path.join(BASE, "logic_utils.py"),
        "symptom": "Sanity check: this is the already-fixed module, should report no bug.",
    },
]

if __name__ == "__main__":
    for i, case in enumerate(DEMO_CASES, start=1):
        print("\n" + "=" * 78)
        print(f"CASE {i}: {os.path.basename(case['target'])}")
        print(f"Reported symptom: {case['symptom']}")
        print("=" * 78)
        agent = GlitchInvestigatorAgent(symptom=case["symptom"])
        report = agent.investigate(case["target"])
        print("\n--- SUMMARY ---")
        print(f"Bug detected: {len(report.initial_failures) > 0}")
        print(f"Verified fixed: {report.verified_fixed}")
        print(f"Final pass rate: {report.final_pass_rate:.0%}")
        print(f"Confidence: {report.confidence:.0%}")
        print(f"Iterations used: {report.iterations_used}")
