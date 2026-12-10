#!/usr/bin/env python3
"""Compile each *.fun, run it on the JVM, compare with its `// RUN:` lines.

    // RUN: function args... => expected stdout   (or !ExceptionName)
Every case runs twice: with and without IR optimisations.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASE = re.compile(r"^// RUN: (.+?) => (.+?)\s*$", re.MULTILINE)

failed = total = 0
for path in sorted(Path(__file__).parent.glob("*.fun")):
    for call, expected in CASE.findall(path.read_text(encoding="utf-8")):
        entry, *args = call.split()
        for flags in ([], ["--no-opt"]):
            total += 1
            p = subprocess.run([sys.executable, "-m", "funnyc.cli", "run", str(path),
                                "--entry", entry] + flags + args,
                               cwd=str(ROOT), capture_output=True, text=True)
            if expected.startswith("!"):
                ok = p.returncode != 0 and expected[1:] in p.stderr
            else:
                ok = p.returncode == 0 and p.stdout.strip() == expected
            if not ok:
                failed += 1
                print("FAIL %s %s %s: got %r %s" % (path.name, call, flags, p.stdout.strip(),
                                                    p.stderr.strip()[:300]))
print("%d/%d e2e checks passed" % (total - failed, total))
sys.exit(1 if failed else 0)
