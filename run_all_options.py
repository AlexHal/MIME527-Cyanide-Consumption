"""Run every command-line option of sgs_drs, so that output/ holds every result the CLI can produce.

    python run_all_options.py                 # everything, in order (long: the full run alone is several minutes)
    python run_all_options.py --dry-run       # print the commands only
    python run_all_options.py --only demo full
    python run_all_options.py --skip full optimize
    python run_all_options.py -n 100          # realizations for plan-compare and paper-compare (default 3)
    python run_all_options.py --with-tests    # also run pytest at the end

Runs, for each NaCN dose (Table 5 mode doses, then the default SGS block values):
    demo, full, single, optimize, plan-compare, paper-compare
plus benchmark (no dose option). Outputs go to output/<command>/ (block) and output/<command>-mode/ (mode).

The mode run of each command goes first, so the tracked results/ folder ends with the default (block)
runs: `optimize` copies its figure and samples to results/ whatever the dose.
A log of every command, its time and its exit code is written to output/run_all_options_log.txt.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMMANDS = ("benchmark", "demo", "full", "single", "optimize", "plan-compare", "paper-compare")
DOSES = ("mode", "block")          # mode first: see the docstring


def build_jobs(commands: list[str], n_compare: int, workers: int) -> list[list[str]]:
    jobs = []
    for cmd in commands:
        if cmd == "benchmark":
            jobs.append([cmd])
            continue
        for dose in DOSES:
            args = [cmd, "--nacn", dose]
            if cmd in ("plan-compare", "paper-compare"):
                args += ["-n", str(n_compare)]
            if cmd != "plan-compare":          # plan-compare has no --workers option
                args += ["--workers", str(workers)]
            jobs.append(args)
    return jobs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", choices=COMMANDS, help="run only these commands")
    ap.add_argument("--skip", nargs="+", choices=COMMANDS, default=[], help="skip these commands")
    ap.add_argument("-n", "--compare-realizations", type=int, default=3,
                    help="realizations for plan-compare and paper-compare (default 3)")
    ap.add_argument("--workers", type=int, default=0, help="worker processes (0 = all cores minus one)")
    ap.add_argument("--with-tests", action="store_true", help="run python -m pytest tests at the end")
    ap.add_argument("--keep-going", action="store_true", help="continue after a failed command")
    ap.add_argument("--dry-run", action="store_true", help="print the commands without running them")
    a = ap.parse_args()

    commands = [c for c in (a.only or COMMANDS) if c not in a.skip]
    jobs = [[sys.executable, "-m", "sgs_drs", *j] for j in build_jobs(commands, a.compare_realizations, a.workers)]
    if a.with_tests:
        jobs.append([sys.executable, "-m", "pytest", "tests"])

    if a.dry_run:
        for i, job in enumerate(jobs, 1):
            print(f"[{i}/{len(jobs)}] " + " ".join(["python", *job[1:]]))
        return 0

    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    log_path = ROOT / "output" / "run_all_options_log.txt"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    failed = []
    t_all = time.time()
    with log_path.open("a", encoding="utf-8") as log:
        log.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')}: {len(jobs)} commands ===\n")
        for i, job in enumerate(jobs, 1):
            line = " ".join(["python", *job[1:]])
            print(f"\n[{i}/{len(jobs)}] {line}", flush=True)
            t0 = time.time()
            code = subprocess.run(job, cwd=ROOT, env=env).returncode
            dt = time.time() - t0
            status = "ok" if code == 0 else f"FAILED (exit {code})"
            print(f"[{i}/{len(jobs)}] {status} in {dt:.0f} s", flush=True)
            log.write(f"{status:>18}  {dt:7.0f} s  {line}\n")
            log.flush()
            if code != 0:
                failed.append(line)
                if not a.keep_going:
                    break

    print(f"\nFinished in {time.time() - t_all:.0f} s. Log: {log_path}")
    if failed:
        print("Failed commands:\n  " + "\n  ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
