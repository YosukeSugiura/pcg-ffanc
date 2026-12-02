#!/usr/bin/env python3
"""Per-frame execution times of an MCU replay log as CSV.

Columns: case, frame, branch, detected, time_ms, cycles.
time_ms = cycles / core_clock_hz * 1000 (core_clock_hz from the header line).
The log may be plain text or gzip. Lines that are not JSON frame records are ignored.

Example (repository root):
  python3 tools/mcu/export_frame_times.py results/c_abs/mcu/board_uart.log.gz \
      --output results/c_abs/mcu/board_frame_times.csv
"""
import argparse
import csv
import gzip
import json
from pathlib import Path


def read_lines(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if line.startswith("{"):
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("log", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    clock = None
    rows = []
    for rec in read_lines(a.log):
        kind = rec.get("kind")
        if kind == "header":
            clock = rec.get("core_clock_hz")
        elif kind == "frame":
            if not clock:
                raise SystemExit("no header with core_clock_hz before the first frame")
            rows.append((rec["case"], rec["frame"], rec["branch"], rec["detected"],
                         rec["cycles"] / clock * 1000.0, rec["cycles"]))
    if not rows:
        raise SystemExit("no frame records")
    with open(a.output, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case", "frame", "branch", "detected", "time_ms", "cycles"])
        for case, frame, branch, det, ms, cyc in rows:
            w.writerow([case, frame, branch, det, f"{ms:.6f}", cyc])
    print(f"{len(rows)} frames -> {a.output}")


if __name__ == "__main__":
    main()
