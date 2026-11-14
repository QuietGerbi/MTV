"""Command-line entry point for reproducible Spin runs."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from .properties import PROPERTIES
from .report import write_report
from .spin_runner import list_claims, run_all


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = ROOT / "model" / "request_response.pml"
DEFAULT_RESULTS = ROOT / "results" / "spin"


def main(argv=None):
    parser = argparse.ArgumentParser(description="HW5 bounded temporal model checking with Spin")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL,
                        help="Promela model file")
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS,
                        help="directory for logs, trails and summary")
    parser.add_argument("--spin", default="spin", help="Spin executable or its path")
    parser.add_argument("--property", action="append", dest="properties",
                        help="run only this claim (can be repeated)")
    options = parser.parse_args(argv)

    if not options.model.is_file():
        parser.error("файл модели не найден: %s" % options.model)
    spin = shutil.which(options.spin)
    if spin is None:
        parser.error("Spin не найден; установите Spin или передайте --spin PATH")

    try:
        claims = list_claims(options.model)
        unknown = set(options.properties or ()) - set(claims)
        if unknown:
            parser.error("свойства отсутствуют в модели: %s" % ", ".join(sorted(unknown)))
        version = subprocess.run([spin, "-V"], text=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, check=False).stdout.strip()
        results = run_all(options.model, options.results, spin,
                          options.properties or None)
    except (OSError, ValueError, FileNotFoundError) as error:
        print("ошибка запуска HW5: %s" % error, file=sys.stderr)
        return 2

    for result in results:
        print("%s: %s (%.3f s)" % (result.property_name, result.status,
                                  result.elapsed_seconds))
        if result.replay_path:
            print("  контрпример: %s" % result.replay_path)
        if result.status == "ERROR":
            print("  лог: %s" % result.log_path)

    report_path = write_report(results, options.results / "summary.md", version,
                               options.model.name)
    print("Отчёт: %s" % report_path)
    return 0 if all(result.status != "ERROR" for result in results) else 1
