#!/usr/bin/env python3
"""Run the last-question regression gate for EN/FR/ZH/mobile CONCURRENTLY on distinct
ports — a lightweight wrapper around test_last_question.py (the gate itself is unchanged).

Usage: python3 test_last_question_parallel.py <repo_dir> [--port N] [--skip-mobile]
Exit 0 = all applicable runs passed, 1 = any failure, 2 = every run not-applicable.
Per-run logs: /tmp/lastq_<repo>_<name>.log
"""
import argparse
import subprocess
import sys
from pathlib import Path

GATE = Path(__file__).resolve().with_name("test_last_question.py")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--port", type=int, default=8600, help="base port; each run gets port+i")
    ap.add_argument("--skip-mobile", action="store_true")
    args = ap.parse_args()
    repo = args.repo.resolve()

    runs = [("EN", []), ("FR", ["--prefix", "fr/"]), ("ZH", ["--prefix", "zh/"])]
    if not args.skip_mobile:
        runs.append(("mobile", ["--mobile", "--branches", "wrong"]))

    procs = []
    for i, (name, extra) in enumerate(runs):
        log_path = Path(f"/tmp/lastq_{repo.name}_{name}.log")
        log = open(log_path, "w")
        cmd = [sys.executable, str(GATE), str(repo), *extra, "--port", str(args.port + i)]
        procs.append((name, log_path, log, subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)))

    failed = na = 0
    for name, log_path, log, p in procs:
        rc = p.wait()
        log.close()
        status = {0: "PASS", 1: "FAIL", 2: "N/A"}.get(rc, f"rc={rc}")
        print(f"  {name:8s} {status:6s} (log: {log_path})")
        if rc == 1:
            failed += 1
        elif rc == 2:
            na += 1
    passed = len(runs) - failed - na
    print(f"{len(runs)} concurrent runs: {passed} passed, {failed} failed, {na} n/a")
    if failed:
        return 1
    return 2 if na == len(runs) else 0


if __name__ == "__main__":
    raise SystemExit(main())
