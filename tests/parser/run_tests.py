"""Parser regression tests: positive/negative programs and AST details."""
from pathlib import Path
import subprocess
import sys
import json

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "tests" / "parser"
CLI = [sys.executable, "-m", "funnyc.cli", "ast"]
ok = bad = 0


def run(*args, input=None):
    return subprocess.run(CLI + list(args), input=input, capture_output=True,
                          text=True, cwd=str(ROOT))


for p in sorted((BASE / "positive").glob("*.fun")):
    r = run(str(p))
    if r.returncode == 0 and '"kind": "Program"' in r.stdout:
        print("PASS", p.name); ok += 1
    else:
        print("FAIL", p.name, r.stderr); bad += 1
for p in sorted((BASE / "negative").glob("*.fun")):
    r = run(str(p))
    if r.returncode != 0 and "Ошибка:" in r.stderr:
        print("PASS (rejected)", p.name, r.stderr.strip()); ok += 1
    else:
        print("FAIL (should reject)", p.name); bad += 1


# Integration/semantic regression checks: modulo token, functional array update,
# and correct multi-line source positions.
def check(name, condition, details=""):
    global ok, bad
    if condition:
        print("PASS", name); ok += 1
    else:
        print("FAIL", name, details); bad += 1


sample = "function f(a: array[], i: int, j: int, v: int) {\n  a[i][j] = v;\n}"
r = run(input=sample)
try:
    ast = json.loads(r.stdout)
    assignment = ast["functions"][0]["body"]["statements"][0]
    outer_update = assignment["value"]
    inner_update = outer_update["value"]
    lowered = (r.returncode == 0 and assignment["kind"] == "Assign"
               and assignment["target"]["kind"] == "Name"
               and outer_update["kind"] == "ArrayUpdate"
               and inner_update["kind"] == "ArrayUpdate")
except (ValueError, KeyError, IndexError, TypeError):
    lowered = False
check("nested array assignment lowers to functional updates", lowered, r.stderr)

sample = "function f() {\n  assert 5 % 2 == 1;\n}"
r = run(input=sample)
check("modulo operator is tokenized and parsed",
      r.returncode == 0 and '"operator": "%"' in r.stdout, r.stderr)

sample = "function f() {\n  assert 1 + 2 * 3 == 7 ==> true;\n  assert true ==> false ==> true;\n}"
r = run(input=sample)
try:
    exprs = [x["expression"] for x in json.loads(r.stdout)["functions"][0]["body"]["statements"]]
    precedence_ok = (exprs[0]["operator"] == "==>"
                     and exprs[0]["left"]["operator"] == "=="
                     and exprs[0]["left"]["left"]["operator"] == "+"
                     and exprs[0]["left"]["left"]["right"]["operator"] == "*"
                     and exprs[1]["operator"] == "==>"
                     and exprs[1]["right"]["operator"] == "==>")
except (ValueError, KeyError, IndexError, TypeError):
    precedence_ok = False
check("expression precedence and implication associativity",
      r.returncode == 0 and precedence_ok, r.stderr)

sample = "function f() {\n  @;\n}"
r = run(input=sample)
check("lexical error reports correct line and column",
      r.returncode != 0 and "2:3:" in r.stderr, r.stderr)

print(f"{ok} passed; {bad} failed")
sys.exit(1 if bad else 0)
