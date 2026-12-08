"""Run every command-line option of sgs_drs on both models, so that output/ holds every result.

    python run_all_options.py                  # everything, both models in parallel (long)
    python run_all_options.py --dry-run        # print the commands only
    python run_all_options.py --models threshold
    python run_all_options.py --only demo full
    python run_all_options.py --skip optimize
    python run_all_options.py -n 100           # realizations for plan-compare and paper-compare (default 3)
    python run_all_options.py --sequential     # one model after the other instead of both at once
    python run_all_options.py --with-tests     # also run pytest at the end

Runs:
  * benchmark once, first and alone (it times the Cholesky update, so it must not share the
    cores; it depends on neither the model nor the dose): output/benchmark/
  * for each model (config.MODELS: threshold = A, contact = B) and each NaCN dose (Table 5
    mode doses, then the SGS block values): demo, full, single, optimize, plan-compare and
    paper-compare, into output/<command>-<model>-<dose>/

The two models run at the same time by default, each on half of the cores; each model's
commands run one after the other, so its SGS cache (output/sgs_realizations/<model>/) is
built by its first command and reused by the rest. The console shows one line per command;
the full output of each command is in output/logs/<command>-<model>-<dose>.log, and a summary
(time and exit code of every command) in output/run_all_options_log.txt.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODELS = ("threshold", "contact")       # config.MODELS
COMMANDS = ("benchmark", "demo", "full", "single", "optimize", "plan-compare", "paper-compare")
DOSES = ("mode", "block")
LOG_DIR = ROOT / "output" / "logs"
SUMMARY = ROOT / "output" / "run_all_options_log.txt"
_lock = threading.Lock()


def model_jobs(model: str, commands: list[str], n_compare: int, workers: int) -> list[tuple[str, list[str]]]:
    """(folder name, sgs_drs arguments) of every command of one model."""
    jobs = []
    for cmd in commands:
        if cmd == "benchmark":
            continue
        for dose in DOSES:
            args = [cmd, "--model", model, "--nacn", dose]
            if cmd in ("plan-compare", "paper-compare"):
                args += ["-n", str(n_compare)]
            if workers:
                args += ["--workers", str(workers)]
            jobs.append((f"{cmd}-{model}-{dose}", args))
    return jobs


def say(msg: str) -> None:
    with _lock:
        print(msg, flush=True)


def run_job(name: str, args: list[str], env: dict, failed: list) -> bool:
    line = "python -m sgs_drs " + " ".join(args)
    say(f"[{time.strftime('%H:%M:%S')}] start  {name}: {line}")
    t0 = time.time()
    with (LOG_DIR / f"{name}.log").open("w", encoding="utf-8") as log:
        code = subprocess.run([sys.executable, "-m", "sgs_drs", *args], cwd=ROOT, env=env,
                              stdout=log, stderr=subprocess.STDOUT).returncode
    dt = time.time() - t0
    status = "ok" if code == 0 else f"FAILED (exit {code})"
    say(f"[{time.strftime('%H:%M:%S')}] {status:<6} {name} in {dt:.0f} s"
        + ("" if code == 0 else f"; see output/logs/{name}.log"))
    with _lock, SUMMARY.open("a", encoding="utf-8") as f:
        f.write(f"{status:>18}  {dt:7.0f} s  {line}\n")
        if code != 0:
            failed.append(name)
    return code == 0


def run_chain(jobs: list[tuple[str, list[str]]], env: dict, failed: list, keep_going: bool) -> None:
    for name, args in jobs:
        if not run_job(name, args, env, failed) and not keep_going:
            say(f"stopping this model's remaining commands after {name} (use --keep-going to continue)")
            return


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", choices=MODELS, default=list(MODELS), help="models to run (default both)")
    ap.add_argument("--only", nargs="+", choices=COMMANDS, help="run only these commands")
    ap.add_argument("--skip", nargs="+", choices=COMMANDS, default=[], help="skip these commands")
    ap.add_argument("-n", "--compare-realizations", type=int, default=3,
                    help="realizations for plan-compare and paper-compare (default 3)")
    ap.add_argument("--workers", type=int, default=0,
                    help="worker processes per command (0 = all cores minus one, split between the models "
                         "when they run in parallel)")
    ap.add_argument("--sequential", action="store_true", help="run the models one after the other")
    ap.add_argument("--with-tests", action="store_true", help="run python -m pytest tests at the end")
    ap.add_argument("--keep-going", action="store_true", help="continue a model's commands after a failure")
    ap.add_argument("--dry-run", action="store_true", help="print the commands without running them")
    a = ap.parse_args()

    commands = [c for c in (a.only or COMMANDS) if c not in a.skip]
    parallel = not a.sequential and len(a.models) > 1
    workers = a.workers
    if parallel and not workers:
        workers = max(1, ((os.cpu_count() or 2) - 1) // len(a.models))
    chains = {m: model_jobs(m, commands, a.compare_realizations, workers) for m in a.models}
    bench = [("benchmark", ["benchmark"])] if "benchmark" in commands else []

    if a.dry_run:
        for name, args in bench:
            print(f"first, alone: {name}: python -m sgs_drs {' '.join(args)}")
        for m, jobs in chains.items():
            print(f"\nmodel {m} ({'in parallel with the other model' if parallel else 'sequential'}):")
            for name, args in jobs:
                print(f"  {name}: python -m sgs_drs {' '.join(args)}")
        if a.with_tests:
            print("\nlast: python -m pytest tests")
        return 0

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    n_jobs = len(bench) + sum(len(j) for j in chains.values())
    with SUMMARY.open("a", encoding="utf-8") as f:
        f.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')}: {n_jobs} commands, models {', '.join(a.models)}"
                f"{' in parallel' if parallel else ''} ===\n")
    failed: list[str] = []
    t_all = time.time()
    for name, args in bench:
        run_job(name, args, env, failed)
    if parallel:
        threads = [threading.Thread(target=run_chain, args=(jobs, env, failed, a.keep_going), name=m)
                   for m, jobs in chains.items()]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    else:
        for jobs in chains.values():
            run_chain(jobs, env, failed, a.keep_going)
    if a.with_tests:
        say("running python -m pytest tests")
        code = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q"], cwd=ROOT, env=env).returncode
        if code != 0:
            failed.append("pytest")

    print(f"\nFinished in {time.time() - t_all:.0f} s. Summary: {SUMMARY}")
    if failed:
        print("Failed: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
