"""Summarize VODKA card-memory samples without exporting paths or log text."""
# SPDX-License-Identifier: GPL-3.0-or-later
import argparse
import json
import re
from pathlib import Path

ANSI = re.compile(r"\x1b\[[0-9;]*m")
FIELD = re.compile(r'\b(card_mb|budget_mb|target_mb|min_headroom_mb|profile)\b"?\s*[:=]\s*"?(Auto|Legacy6|Stock|-?\d+(?:\.\d+)?)\b')


def summarize(lines):
    peaks = []
    targets = []
    budgets = []
    headroom = []
    profiles = set()
    hitches = 0
    exceeded = 0
    for raw in lines:
        line = ANSI.sub("", raw)
        if "hitch: frame interval" in line:
            hitches += 1
        if "Pulse X first pager sample" in line:
            mode = dict(FIELD.findall(line)).get("profile")
            if mode in {"Stock", "Auto", "Legacy6"}:
                profiles.add(mode)
        if "card_mb" not in line:
            continue
        fields = dict(FIELD.findall(line))
        try:
            used = float(fields["card_mb"])
            budget = float(fields["budget_mb"])
            target = float(fields["target_mb"])
        except (KeyError, ValueError):
            continue
        if used < 0 or not 0 < target <= budget:
            continue
        peaks.append(used)
        targets.append(target)
        budgets.append(budget)
        exceeded += used > budget
        if "min_headroom_mb" in fields:
            try:
                headroom.append(float(fields["min_headroom_mb"]))
            except ValueError:
                pass
    return {
        "profiles_seen": sorted(profiles),
        "samples": len(peaks),
        "peak_sampled_usage_mib": max(peaks, default=None),
        "minimum_budget_mib": min(budgets, default=None),
        "minimum_target_mib": min(targets, default=None),
        "maximum_target_mib": max(targets, default=None),
        "samples_over_budget": exceeded if peaks else None,
        "minimum_logged_headroom_mib": min(headroom, default=None),
        "hitch_messages": hitches,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="One text log for one measured session")
    args = parser.parse_args()
    with args.log.open(encoding="utf-8-sig", errors="replace") as source:
        report = summarize(source)
    print(json.dumps(report, indent=2, allow_nan=False))
    if not report["samples"]:
        parser.error("No usable card samples. Do not treat missing data as a zero-memory run.")
