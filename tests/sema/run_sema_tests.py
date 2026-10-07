#!/usr/bin/env python3
"""HW3 tests: positive/negative programs, unifier, annotated AST, CLI.

    python3 tests/run_sema_tests.py

Формат негативных тестов: на строке, где ожидается ошибка, стоит комментарий
    // ERROR E_CODE col=N [; ERROR E_CODE2 col=M]
Тест проходит, если множество (строка, код, столбец) найденных ошибок в точности
равно множеству ожидаемых. Позитивные программы должны давать 0 ошибок.
"""
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from funnyc.sema import analyze                                     # noqa: E402
from funnyc.sema import typesys as T                                # noqa: E402
from funnyc.sema.annotate import node_to_dict                       # noqa: E402

FAILED = []
TOTAL = [0]


def check(name, cond, detail=""):
    TOTAL[0] += 1
    if cond:
        print("[OK  ] " + name)
    else:
        print("[FAIL] " + name + (("\n         " + detail) if detail else ""))
        FAILED.append(name)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


MARK = re.compile(r"ERROR\s+(E_[A-Z_]+)\s+col=(\d+)")


def expected_errors(src):
    exp = []
    for ln, line in enumerate(src.split("\n"), 1):
        if "//" in line:
            for code, col in MARK.findall(line.split("//", 1)[1]):
                exp.append((ln, code, int(col)))
    return sorted(exp)


def walk(d):
    """Обход сериализованного AST (dict)."""
    if isinstance(d, dict):
        if "kind" in d:
            yield d
        for v in d.values():
            yield from walk(v)
    elif isinstance(d, list):
        for x in d:
            yield from walk(x)


# ---------------------------------------------------------------- 1. positive
def test_positive():
    for path in sorted(glob.glob(os.path.join(ROOT, "tests/sema/positive/*.fun"))):
        res = analyze(read(path))
        name = "positive/" + os.path.basename(path)
        check(name + ": no errors", res.ok, "; ".join(str(e) for e in res.errors))
        if res.ast is None:
            continue
        # каждое выражение аннотировано конкретным (не ошибочным, не открытым) типом
        EXPR = {"Int", "Bool", "Name", "Unary", "Binary", "Index", "Call", "ArrayUpdate"}
        bad = [(n["kind"], n["line"], n["column"], n.get("type"))
               for n in walk(node_to_dict(res.ast))
               if n["kind"] in EXPR and (n.get("type") is None or "<error>" in n["type"] or "?T" in n["type"])]
        check(name + ": every expression has a concrete type", not bad, str(bad[:3]))
        check(name + ": annotated AST is JSON-serializable", bool(json.dumps(res.to_dict())))


# ---------------------------------------------------------------- 2. negative
def test_negative():
    for path in sorted(glob.glob(os.path.join(ROOT, "tests/sema/negative/*.fun"))):
        src = read(path)
        name = "negative/" + os.path.basename(path)
        res = analyze(src)
        got = sorted((e.line, e.code, e.column) for e in res.errors)
        exp = expected_errors(src)
        check(name + ": expected errors (code, line, column)", got == exp,
              "expected=%s\n         got=     %s" % (exp, got))
        check(name + ": every error has position and message",
              all(e.line >= 1 and e.column >= 1 and len(e.message) > 5 and "None" not in e.message
                  for e in res.errors))
        check(name + ": at least 2 errors reported (no stop after the first)", len(exp) >= 2)


# ---------------------------------------------------------------- 3. unifier
def test_unifier():
    I, B = T.INT, T.BOOL
    check("unify: int~int", T.unify(I, I))
    check("unify: int!~bool", not T.unify(I, B))
    v = T.TVar()
    check("unify: tvar~int binds", T.unify(v, I) and T.show(v) == "int")
    check("unify: bound tvar !~ bool", not T.unify(v, B))
    a, b = T.TVar(), T.TVar()
    T.unify(a, b)
    T.unify(b, B)
    check("unify: tvar chain", T.show(a) == "bool")
    e = T.TVar()
    check("unify: array(tvar)~array(int)", T.unify(T.Array(e), T.Array(I)) and T.show(e) == "int")
    check("unify: array(int)!~array(bool)", not T.unify(T.Array(I), T.Array(B)))
    check("unify: array!~int", not T.unify(T.Array(I), I))
    o = T.TVar()
    check("unify: occurs check", not T.unify(o, T.Array(o)))
    f1 = T.Func([I, T.Array(B)], [I])
    check("unify: func structural eq", T.unify(f1, T.Func([I, T.Array(B)], [I])))
    check("unify: func arity mismatch", not T.unify(f1, T.Func([I], [I])))
    check("unify: func param mismatch", not T.unify(f1, T.Func([I, B], [I])))
    check("unify: error is compatible with anything", T.unify(T.ERROR, I) and T.unify(B, T.ERROR))
    w = T.TVar()
    T.unify(w, T.ERROR)
    check("unify: tvar~error binds silently", not T.is_open(w) and T.unify(w, I))
    check("show: nested types", T.show(T.Array(T.Array(I))) == "int[][]" and T.show(f1) == "(int, bool[]) -> int")
    check("parse_type_name", T.parse_type_name("bool[][]") is not None and T.parse_type_name("string") is None
          and T.parse_type_name("array") is None)


# ----------------------------------------------------------- 4. annotated AST
def find(d, kind, **match):
    for n in walk(d):
        if n["kind"] == kind and all(n.get(k) == v for k, v in match.items()):
            yield n


def test_annotations():
    d = analyze(read(os.path.join(ROOT, "tests/sema/positive/inference.fun"))).to_dict()["ast"]
    y = next(find(d, "VarDecl", name="y"))
    z = next(find(d, "VarDecl", name="z"))
    k = next(find(d, "VarDecl", name="k"))
    check("infer: `var y = a` -> int[], inferred", y["type"] == "int[]" and y["inferred"] is True)
    check("infer: `var z; z = flag` -> bool, inferred", z["type"] == "bool" and z["inferred"] is True)
    check("infer: `var k: int` explicit, not inferred", k["type"] == "int" and k["inferred"] is False)
    first_x = next(find(d, "Name", name="x"))
    check("infer: `x = n + 1` -> x: int", first_x["type"] == "int")
    flag = next(find(d, "Name", name="flag"))
    check("infer: `flag = x > 3` -> bool", flag["type"] == "bool")
    fn = d["functions"][0]
    kinds = {s["name"]: s for s in fn["symbols"]}
    check("symbols: params / returns / locals recorded",
          kinds["n"]["kind"] == "param" and kinds["r"]["kind"] == "return"
          and kinds["x"]["kind"] == "local" and kinds["x"]["inferred"] is True)
    ids = [s["id"] for s in fn["symbols"]]
    check("symbols: ids are unique", len(ids) == len(set(ids)))

    d = analyze(read(os.path.join(ROOT, "tests/sema/positive/calls.fun"))).to_dict()["ast"]
    sigs = {f["name"]: f["signature"] for f in d["functions"]}
    check("signature: fact", sigs["fact"] == "(int) -> int")
    g = next(find(d, "Name", name="g"))
    check("infer: `g = fact` -> function type", g["type"] == "(int) -> int")
    calls = [c for c in find(d, "Call") if c["function"].get("name") == "g"]
    check("call through inferred function value is int", calls and all(c["type"] == "int" for c in calls))

    d = analyze(read(os.path.join(ROOT, "tests/sema/positive/arrays.fun"))).to_dict()["ast"]
    idx = [n for n in find(d, "Index") if n["array"].get("name") == "m"]
    check("index types: m[i] is int[]", any(n["type"] == "int[]" for n in idx))
    upd = [n for n in find(d, "ArrayUpdate")
           if n["array"].get("name") == "r" and n["type"] == "int[][]"]
    check("ArrayUpdate type is the array type", upd and all(n["type"] == "int[][]" for n in upd))

    d = analyze(read(os.path.join(ROOT, "tests/sema/positive/scopes.fun"))).to_dict()["ast"]
    xs = [s for s in d["functions"][0]["symbols"] if s["name"] == "x"]
    check("scopes: shadowing creates a second symbol", len(xs) == 2 and xs[0]["id"] != xs[1]["id"]
          and {s["type"] for s in xs} == {"int", "bool"})
    ts = [s for s in d["functions"][0]["symbols"] if s["name"] == "t"]
    check("scopes: sibling blocks have independent `t`", {s["type"] for s in ts} == {"int", "bool"})


# --------------------------------------------------------------------- 5. CLI
def run_cli(*args):
    return subprocess.run([sys.executable, "-m", "funnyc.cli", "sema"] + list(args),
                          capture_output=True, text=True, encoding="utf-8", cwd=ROOT)


def test_cli():
    p = run_cli(os.path.join(ROOT, "tests/sema/positive/basic.fun"))
    out = json.loads(p.stdout) if p.stdout.strip() else {}
    check("cli: correct program -> exit 0, ok=true", p.returncode == 0 and out.get("ok") is True and not p.stderr)
    p = run_cli(os.path.join(ROOT, "tests/sema/negative/n09_multi.fun"))
    out = json.loads(p.stdout)
    check("cli: erroneous program -> exit 1, errors in JSON and stderr",
          p.returncode == 1 and out["ok"] is False and len(out["errors"]) == 6 and "E_TYPE_MISMATCH" in p.stderr)
    check("cli: errors keep an AST (annotated, with <error> types)", out["ast"] is not None)
    p = run_cli(os.path.join(ROOT, "tests/sema/negative/s02_syntax.fun"), "--format", "errors")
    check("cli: syntax errors -> exit 1, no AST", p.returncode == 1 and p.stdout.strip() == "")
    p = run_cli(os.path.join(ROOT, "tests/sema/positive/basic.fun"), "--format", "tree")
    check("cli: tree output has types", p.returncode == 0 and "Binary operator='<' : bool" in p.stdout)
    p = run_cli(os.path.join(ROOT, "tests/sema/positive/basic.fun"), "--parse-only")
    check("cli: --parse-only keeps HW2 output (no positions / annotations)",
          p.returncode == 0 and '"kind": "Program"' in p.stdout
          and '"line"' not in p.stdout and '"symbol"' not in p.stdout)


if __name__ == "__main__":
    test_positive()
    test_negative()
    test_unifier()
    test_annotations()
    test_cli()
    print("\n%d/%d checks passed" % (TOTAL[0] - len(FAILED), TOTAL[0]))
    sys.exit(1 if FAILED else 0)
