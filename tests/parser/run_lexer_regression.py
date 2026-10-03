"""Run the original HW1 lexer regression cases on both DFA variants."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from funnyc.lexer.build import build_lexer_automaton
from funnyc.lexer.tests_runner import run_test_cases
CASES = ROOT / "tests" / "lexer" / "test_cases.json"

with CASES.open(encoding="utf-8") as f:
    cases = json.load(f)

result = build_lexer_automaton()
failed = 0
for label, dfa in (("full DFA", result.dfa), ("minimized DFA", result.min_dfa)):
    results, passed, total = run_test_cases(dfa, cases)
    print("{}: {}/{} passed".format(label, passed, total))
    for case in results:
        if case["status"] != "PASS":
            failed += 1
            print("  FAIL {}: expected {}, got {}; expected errors {}, got {}".format(
                case["name"], case["expected_tokens"], case["got_tokens"],
                case["expected_error_positions"], case["got_error_positions"]))
raise SystemExit(1 if failed else 0)
