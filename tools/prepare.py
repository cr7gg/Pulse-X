#!/usr/bin/env python3
"""Create a separate, pinned VODKA working tree with the Pulse X changes."""
# SPDX-License-Identifier: GPL-3.0-or-later
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = "https://github.com/skuza-oss/vodka.git"
COMMIT = "6a4f304a73eb96a7ba3504a956ec93f4d6527614"
TAG = "v0.7.7"
GPU = Path("crates/larp-gpu/src")
PAGER = GPU / "pager.rs"
MODULE = GPU / "pulse_x.rs"
HOOK = '#[path = "pulse_x.rs"]\nmod pulse_x;'
FILES = [PAGER, MODULE, Path("pulse_launcher.rs"), Path("Play-Pulse-X.cmd"), Path("PULSE-X.md")]


def patch_pager(source):
    """Only change the two target comparisons in elastic_next."""
    if "pulse_x" in source:
        raise ValueError("Pulse X marker already present")
    starts = list(re.finditer(r"(?m)^fn elastic_next\s*\(", source))
    if len(starts) != 1:
        raise ValueError("Expected exactly one top-level elastic_next")
    start = starts[0].start()
    signature = re.search(r"\)\s*->\s*u64\s*\{", source[start:])
    if not signature:
        raise ValueError("Unexpected function signature")
    at = start + signature.end()
    if not re.search(r"\btarget\s*:\s*u64\b", source[start:at]):
        raise ValueError("Missing byte target")
    end = re.search(r"(?m)^\}", source[at:])
    if not end:
        raise ValueError("Missing function end")
    body = source[at:at + end.start()]
    if len(re.findall(r"\btarget\b", re.sub(r"//[^\n]*", "", body))) != 2:
        raise ValueError("Unrecognized target usage")
    for pattern, replacement in [
        (r"(card\.saturating_sub\(room\)\s*\+\s*ELASTIC_STEP\s*<=\s*)target\b", r"\1pulse_x_limits.grow"),
        (r"(\bcard\s*>\s*)target\b", r"\1pulse_x_limits.trim"),
    ]:
        body, n = re.subn(pattern, replacement, body)
        if n != 1:
            raise ValueError("Unexpected pager policy. No changes applied.")
    if "used.div_ceil(ELASTIC_STEP)" not in body or "budget.saturating_sub" not in body:
        raise ValueError("Unrecognized allocation floor")
    insertion = "\n    let pulse_x_limits = pulse_x::limits(target);"
    return (source[:at] + insertion + body + source[at + end.start():]).rstrip() + "\n\n" + HOOK + "\n"


def git(*args, cwd=None):
    return subprocess.run(["git", *map(str, args)], cwd=cwd, check=True,
                          text=True, encoding="utf-8", stdout=subprocess.PIPE).stdout.strip()


def apply(tree):
    # Only operate on a fresh clone, never on the user's existing working tree.
    if git("rev-parse", "HEAD", cwd=tree) != COMMIT:
        raise ValueError("The upstream revision does not match the pin")
    if git("status", "--porcelain", cwd=tree):
        raise ValueError("Unexpected files in the new checkout")
    if any((tree / p).exists() for p in FILES[1:]):
        raise ValueError("Destination collision")
    pager = tree / PAGER
    patched = patch_pager(pager.read_text(encoding="utf-8"))
    git("switch", "-c", "pulse-x-auto", cwd=tree)
    pager.write_bytes(patched.encode("utf-8"))
    shutil.copyfile(ROOT / "runtime/pulse_x.rs", tree / MODULE)
    shutil.copyfile(ROOT / "runtime/launcher.rs", tree / "pulse_launcher.rs")
    cmd = (ROOT / "runtime/Play-Pulse-X.cmd").read_text(encoding="utf-8")
    (tree / "Play-Pulse-X.cmd").write_bytes(cmd.replace("\n", "\r\n").encode("utf-8"))
    shutil.copyfile(ROOT / "PULSE-X.md", tree / "PULSE-X.md")
    git("add", "--", *FILES, cwd=tree)
    git("-c", "core.whitespace=cr-at-eol", "diff", "--cached", "--check", cwd=tree)
    print(git("diff", "--cached", "--stat", cwd=tree))


def prepare(dest, local=None):
    if dest.exists():
        raise ValueError("Choose an unused destination. No existing tree will be overwritten.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if local:
        git("clone", "--no-local", "--no-checkout", "--", local.resolve(), dest)
    else:
        git("clone", "--depth", "1", "--branch", TAG, "--single-branch",
            "--no-checkout", "--", UPSTREAM, dest)
    git("switch", "--detach", COMMIT, cwd=dest)
    apply(dest)
    print("Prepared", dest)
    print("Modifications are staged for inspection. Nothing has been pushed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--local", type=Path, help="Local VODKA git repository containing the pinned commit")
    args = parser.parse_args()
    try:
        prepare(args.destination.resolve(), args.local)
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        sys.exit("Stopped: " + str(exc))
