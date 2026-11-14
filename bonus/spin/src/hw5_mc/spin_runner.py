"""Run named inline LTL claims with Spin and preserve logs and trails."""

from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import subprocess
import time
from typing import Optional


CLAIM_PATTERN = re.compile(r"^\s*ltl\s+(\w+)\s*\{", re.MULTILINE)
ERRORS_PATTERN = re.compile(r"errors:\s*(\d+)")


@dataclass
class CheckResult:
    property_name: str
    status: str
    elapsed_seconds: float
    command: list
    log_path: Path
    replay_path: Optional[Path]
    trail_path: Optional[Path]
    output: str


def list_claims(model_path):
    """Return inline Promela LTL claim names in their source order."""
    text = Path(model_path).read_text(encoding="utf-8")
    return CLAIM_PATTERN.findall(text)


def _run(command, cwd):
    return subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)


def run_property(model_path, property_name, output_root, spin="spin"):
    """Verify one LTL claim; store Spin output and a replay for counterexamples."""
    model_path = Path(model_path).resolve()
    output_root = Path(output_root).resolve()
    if property_name not in list_claims(model_path):
        raise ValueError("Свойство %s не объявлено в %s" % (property_name, model_path))
    spin_path = shutil.which(spin)
    if spin_path is None:
        raise FileNotFoundError("Spin не найден: задайте путь через --spin или установите Spin")

    run_dir = output_root / property_name
    run_dir.mkdir(parents=True, exist_ok=True)
    command = [spin_path, "-run", "-a", "-ltl", property_name, str(model_path)]
    start = time.perf_counter()
    completed = _run(command, run_dir)
    elapsed = time.perf_counter() - start
    output = completed.stdout
    log_path = run_dir / "spin.log"
    log_path.write_text(output, encoding="utf-8")

    match = ERRORS_PATTERN.search(output)
    if completed.returncode != 0 and match is None:
        status = "ERROR"
    elif match is None:
        status = "ERROR"
        output += "\nSpin output does not contain an errors count.\n"
        log_path.write_text(output, encoding="utf-8")
    else:
        status = "TRUE" if int(match.group(1)) == 0 else "FALSE"

    trails = sorted(run_dir.glob("*.trail"))
    trail_path = trails[0] if trails else None
    replay_path = None
    if status == "FALSE" and trail_path is not None:
        pan_path = run_dir / "pan"
        replay_command = [str(pan_path), "-r", trail_path.name, "-N", property_name,
                          "-g", "-v"]
        replay = _run(replay_command, run_dir)
        replay_path = run_dir / "counterexample.txt"
        replay_path.write_text(replay.stdout, encoding="utf-8")

    if completed.returncode != 0 and status != "FALSE":
        status = "ERROR"
    return CheckResult(property_name, status, elapsed, command, log_path,
                       replay_path, trail_path, output)


def run_all(model_path, output_root, spin="spin", selected=None):
    claims = list_claims(model_path)
    names = selected if selected else claims
    unknown = set(names) - set(claims)
    if unknown:
        raise ValueError("В модели нет свойств: %s" % ", ".join(sorted(unknown)))
    return [run_property(model_path, name, output_root, spin) for name in names]
