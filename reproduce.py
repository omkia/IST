"""Verify the release and regenerate the aggregate analysis in a fresh directory."""
import argparse
import csv
import hashlib
import io
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
STEPS = [
    "analyze", "figures", "audit/estimate", "audit/crosscheck",
    "evidence/sensitivity", "evidence/precision", "evidence/ties",
    "evidence/check_bounds", "ist_review/benchmarks", "ist_review/stability",
    "ist_review/scope", "ist_review/check_browser", "field/analysis",
    "revision/diagnostics", "revision/tie_checks", "revision/check_results",
    "panel/analyze", "panel/paired", "panel/verify", "panel/capacity", "panel/capacity_check",
    "temporal/dates", "temporal/replay", "temporal/weighted", "bridge/replay",
    "context/draw", "context/tie", "context/replay", "context/verify",
]
GROUPS = {
    "context/results": "tie_year tie_summary coverage uncertainty omissions earlier rotations independent cluster_summary capacity_bounds",
    "bridge/results": "choices experience work reach",
    "results": "annual age_rates portfolios_expanded decomposition decomposition_age",
    "audit/results": "reliability confusion labels estimates bounds crosscheck exact_edits",
    "evidence/results": "sensitivity precise ties verified_bounds",
    "ist_review/results": "comparisons comparison_summary influence scope_sensitivity",
    "field/results": "effort linked_results trace_coverage",
    "revision/results": "edit_pooled edit_years merge_diagnostics merge_rank_groups tie_sensitivity",
    "temporal/results": "temporal omissions merge_conditioning weighted",
    "panel/results": "flow_summary outcomes sensitivity project_table omit_one ranks paired paired_omissions capacity direction curve_points",
}
OUTPUTS = [Path("legacy_study")/group/(name+".csv") for group, names in GROUPS.items()
           for name in names.split()]
OUTPUTS += [Path("legacy_study/figures")/(name+"."+fmt)
            for name in ("recognition", "vintages") for fmt in ("pdf","png")]

OUTPUTS += [Path("legacy_study/panel/results/capacity."+fmt) for fmt in ("pdf","png")]

def verify_release():
    files = set()
    for line in (ROOT/"SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        file = Path(name)
        source = (ROOT/file).resolve()
        if not source.is_relative_to(ROOT) or file in files or not source.is_file():
            raise SystemExit(f"Invalid or missing release file: {file}")
        if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"SHA-256 mismatch: {file}")
        files.add(file)
    required = set(OUTPUTS) | {Path("paper_tables.md"), Path("check_tables.py"), Path("reproduce.py")}
    if not required <= files:
        raise SystemExit(f"Incomplete manifest: {required-files}")
    print(f"Verified {len(files)} SHA-256 digests.", flush=True)
    return files

def check_csv(ref, got, name):
    def records(data):
        return list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))
    lhs, rhs = records(ref), records(got)
    assert len(lhs) == len(rhs) and lhs[0] == rhs[0], f"CSV shape or header: {name}"
    for i, (a, b) in enumerate(zip(lhs, rhs), 1):
        assert len(a) == len(b), f"{name}, row {i} width"
        for col, x, y in zip(lhs[0], a, b):
            if x == y:
                continue
            try:
                same = math.isclose(float(x), float(y), rel_tol=1e-9, abs_tol=1e-9)
            except ValueError:
                same = False
            if not same:
                raise ValueError(f"{name}, row {i}, {col}: expected {x!r}, got {y!r}")

def rebuild(files, work, strict):
    # Withhold the reference outputs and printed tables until the calculations finish.
    for file in files:
        if file in OUTPUTS or file.parts[0] != "legacy_study":
            continue
        target = work/file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/file, target)
    env = dict(os.environ, PYTHONUTF8="1", MPLBACKEND="Agg")
    for step in STEPS:
        print(f"Running {step}.py", flush=True)
        run = subprocess.run([sys.executable, f"legacy_study/{step}.py"], cwd=work,
                             env=env, stdout=subprocess.PIPE)
        if run.returncode:
            sys.stderr.buffer.write(run.stdout)
            run.check_returncode()
    exact = 0
    for file in OUTPUTS:
        ref, got = (ROOT/file).read_bytes(), (work/file).read_bytes()
        if ref == got:
            exact += 1
        elif strict:
            raise ValueError(f"Byte mismatch: {file}")
        elif file.suffix == ".csv":
            check_csv(ref, got, file)
            print(f"Numerically matched with formatting or rounding differences: {file}")
        else:
            signature = b"%PDF-" if file.suffix == ".pdf" else b"\x89PNG\r\n\x1a\n"
            assert got.startswith(signature) and len(got)>1024, f"Invalid figure: {file}"
            print(f"WARNING: figure bytes differ. Inspect the regenerated file: {file}")
    from check_tables import check
    check(work, ROOT/"paper_tables.md")
    print(f"Rebuilt {len(OUTPUTS)} outputs. Exact file matches: {exact}/{len(OUTPUTS)}.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true", help="Check release digests without installing packages")
    parser.add_argument("--strict", action="store_true", help="Require every generated file to match byte for byte")
    parser.add_argument("--output", type=Path, help="Keep the working tree at a new path")
    args = parser.parse_args()
    files = verify_release()
    if args.verify_only:
        return
    if args.output:
        work = args.output.resolve()
        work.mkdir(parents=True, exist_ok=False)
        rebuild(files, work, args.strict)
        print(f"Rebuilt files: {work}")
    else:
        with tempfile.TemporaryDirectory(prefix="ist-") as directory:
            rebuild(files, Path(directory), args.strict)

if __name__ == "__main__":
    if not __debug__:
        sys.exit("Re-run with assertions enabled (unset PYTHONOPTIMIZE and omit -O).")
    main()
