"""`compile` and `run` commands.

    python3 -m funnyc.cli compile FILE -o DIR [--entry NAME] [--no-opt]
    python3 -m funnyc.cli run FILE [ARGS...] [--entry NAME]
Arguments: 5, true, [1,2,3], [[1],[2,3]] (no spaces inside brackets).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .jasmin import generate

ROOT = Path(__file__).resolve().parents[2]
PASSES = ("const", "algebraic", "cse", "dce")


class ToolError(RuntimeError):
    pass


def class_name_for(path):
    words = re.split(r"[^A-Za-z0-9]+", Path(path).stem)
    name = "".join(w[:1].upper() + w[1:] for w in words)
    if not name or name[0].isdigit() or name in ("ImmutableIntArray", "ImmutableArray", "FunnyRuntime"):
        name = "Funny" + name
    return name


def _tool(name):
    found = shutil.which(name)
    if not found:
        raise ToolError("'%s' not found in PATH (install a JDK)" % name)
    return found


def _check(command):
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode != 0:
        raise ToolError("%s failed:\n%s%s" % (Path(command[0]).name, done.stdout, done.stderr))
    return done.stdout


def jasmin_command():
    for jar in (os.environ.get("JASMIN_JAR"), ROOT / "lib" / "jasmin.jar",
                "/usr/share/java/jasmin-sable.jar"):
        if jar and Path(jar).is_file():
            if str(jar).startswith("/usr/share/") and shutil.which("jasmin"):
                break          # the system wrapper sets up the classpath itself
            return [_tool("java"), "-jar", str(jar)]
    if shutil.which("jasmin"):
        return [shutil.which("jasmin")]
    raise ToolError("Jasmin not found: put it in lib/jasmin.jar or set JASMIN_JAR")


def runtime_jar():
    sources = sorted((ROOT / "runtime").glob("*.java"))
    jar = ROOT / "build" / "funny-runtime.jar"
    if jar.is_file() and all(jar.stat().st_mtime >= s.stat().st_mtime for s in sources):
        return jar
    jar.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        _check([_tool("javac"), "-Xlint:-options", "-source", "8", "-target", "8",
                "-encoding", "utf-8", "-d", tmp] + [str(s) for s in sources])
        _check([_tool("jar"), "cf", str(jar), "-C", tmp, "."])
    return jar


def assemble(program, name, out_dir, entry=None, keep=False):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    source = out_dir / (name + ".j")
    source.write_text(generate(program, name, entry), encoding="ascii")
    target = out_dir / (name + ".class")
    if target.exists():
        target.unlink()
    log = _check(jasmin_command() + ["-d", str(out_dir), str(source)])
    if not target.is_file():
        raise ToolError("Jasmin produced no class file:\n" + log)
    shutil.copy(str(runtime_jar()), str(out_dir / "funny-runtime.jar"))
    if not keep:
        source.unlink()
    return target


def main(argv=None):
    ap = argparse.ArgumentParser(prog="funnyc")
    ap.add_argument("command", choices=("compile", "run"))
    ap.add_argument("file")
    ap.add_argument("args", nargs="*", help="arguments of the entry function (run)")
    ap.add_argument("-o", "--out", default="out")
    ap.add_argument("--entry", help="function called by main (default: main or the only one)")
    ap.add_argument("--no-opt", action="store_true")
    ap.add_argument("--keep-jasmin", action="store_true")
    ap.add_argument("--emit-jasmin", action="store_true", help="print Jasmin and stop")
    ns = ap.parse_intermixed_args(argv)

    from funnyc.ir import lower_program, optimize_program
    from funnyc.sema import analyze
    from funnyc.sema.cli import print_diagnostics

    try:
        source = Path(ns.file).read_text(encoding="utf-8")
        result = analyze(source)
        if not result.ok:
            print_diagnostics(result.errors, source, ns.file)
            return 1
        program = lower_program(result.ast)
        if not ns.no_opt:
            program = optimize_program(program, PASSES)
        name = class_name_for(ns.file)
        if ns.emit_jasmin:
            print(generate(program, name, ns.entry), end="")
            return 0
        if ns.command == "compile":
            print(assemble(program, name, ns.out, ns.entry, ns.keep_jasmin))
            return 0
        entry = ns.entry
        if entry is None and len(program.functions) > 1 and \
                all(f.name != "main" for f in program.functions):
            raise ToolError("several functions and no 'main': pass --entry NAME")
        with tempfile.TemporaryDirectory() as tmp:
            assemble(program, name, tmp, entry)
            classpath = tmp + os.pathsep + str(Path(tmp) / "funny-runtime.jar")
            return subprocess.run([_tool("java"), "-cp", classpath, name] + ns.args).returncode
    except (OSError, ValueError, ToolError) as error:
        print("error: %s" % error, file=sys.stderr)
        return 2
