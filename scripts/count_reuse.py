"""Measure how much code is reused from Mining-Project/ (the group's earlier stockpile DRS).

Two views:
  1. In sgs_drs/: lines inside "[Mining-Project reuse begin ...]" / "[Mining-Project reuse end]"
     tags, against all code lines of the package.
  2. In Mining-Project/: lines of the functions that were reused, against all of its Python
     code (the duplicate Submission/ folder is excluded).

Code lines = non-blank lines that are not comments. Run from the repo root:
    python scripts/count_reuse.py
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BEGIN, END = "[Mining-Project reuse begin", "[Mining-Project reuse end]"

# Functions of Mining-Project that sgs_drs reuses (verbatim or adapted)
REUSED_FUNCTIONS = {
    "threshold_characterization.py": ["characterize_next_threshold"],
    "output_statistics.py": ["safe_div", "compute_output_statistics"],
    "out_plot.py": ["plot_modes", "plot_ore_levels"],
    "bayesian_stockout_regression.py": ["normal_pdf", "normal_cdf", "rbf_kernel", "expected_improvement",
                                        "eval_candidate", "gp_posterior_predictive",
                                        "optimize_critical_ore2_level"],
    "DRS_Simulator.py": ["run_simulation"],
}


def is_code(line: str) -> bool:
    s = line.strip()
    return bool(s) and not s.startswith("#")


def tagged_lines(path: Path) -> tuple[int, int, list[str]]:
    """(code lines in file, code lines inside reuse tags, tag sources)."""
    total = reused = 0
    inside = False
    sources = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if BEGIN in line:
            inside = True
            sources.append(line.split(BEGIN, 1)[1].strip(" :").split(".", 1)[0].strip())
            continue
        if END in line:
            inside = False
            continue
        if is_code(line):
            total += 1
            reused += inside
    return total, reused, sources


def function_lines(path: Path, names: list[str]) -> int:
    src = path.read_text(encoding="utf-8").splitlines()
    tree = ast.parse("\n".join(src))
    count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in names:
            count += sum(is_code(line) for line in src[node.lineno - 1:node.end_lineno])
    return count


def main() -> None:
    print("1) sgs_drs/: code reused from Mining-Project")
    pkg_total = pkg_reused = 0
    for f in sorted((ROOT / "sgs_drs").rglob("*.py")):
        total, reused, _ = tagged_lines(f)
        pkg_total += total
        pkg_reused += reused
        if reused:
            print(f"   {f.relative_to(ROOT).as_posix():28s} {reused:4d} of {total:4d} code lines")
    print(f"   TOTAL                        {pkg_reused:4d} of {pkg_total:4d} code lines "
          f"({100 * pkg_reused / pkg_total:.1f}% of the package)")

    print("\n2) Mining-Project/: share of its code that was reused")
    mp = ROOT / "Mining-Project"
    mp_total = sum(sum(is_code(l) for l in f.read_text(encoding="utf-8").splitlines()) for f in mp.glob("*.py"))
    mp_reused = 0
    for fname, names in REUSED_FUNCTIONS.items():
        n = function_lines(mp / fname, names)
        mp_reused += n
        print(f"   {fname:34s} {n:4d} code lines ({', '.join(names)})")
    print(f"   TOTAL                              {mp_reused:4d} of {mp_total:4d} code lines "
          f"({100 * mp_reused / mp_total:.1f}% of Mining-Project)")


if __name__ == "__main__":
    main()
