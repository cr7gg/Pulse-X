#!/usr/bin/env python3
"""Run standalone Rust tests and exercise a patched checkout's actual pager function."""
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from prepare import ROOT, PAGER, MODULE, git, patch_pager, COMMIT


def extract(text):
    match = re.search(r"(?ms)^fn elastic_next\s*\(.*?^\}", text)
    if match is None:
        raise ValueError("Cannot isolate elastic_next")
    return match.group(0)


def run_profiles(test, folder):
    exe = folder / (test.stem + ".exe")
    subprocess.run(["rustc", "--edition=2021", "--test", test, "-o", exe], check=True)
    for profile in ["off", "6g", "auto", "unknown", None]:
        env = os.environ.copy()
        if profile is None:
            env.pop("PULSE_X_PROFILE", None)
        else:
            env["PULSE_X_PROFILE"] = profile
        subprocess.run([exe], env=env, check=True)


def verify(tree, folder):
    if git("rev-parse", "HEAD", cwd=tree) != COMMIT:
        raise ValueError("Verify the staged patch before committing")
    original = git("show", "HEAD:" + PAGER.as_posix(), cwd=tree)
    current = (tree / PAGER).read_text(encoding="utf-8")
    if patch_pager(original) != current:
        raise ValueError("Unexpected patch content")
    shutil.copyfile(tree / MODULE, folder / "pulse_x.rs")
    test = folder / "comparison.rs"
    # Pull constants from the same revision as both decision functions.
    constants = re.findall(r"(?m)^const ELASTIC_(?:STEP|CALM): u64 = [0-9_ <]+;", original)
    if len(constants) != 2:
        raise ValueError("Unrecognized upstream pager constants")
    code = (ROOT / "tests/comparison.rs.in").read_text(encoding="utf-8")
    code = code.replace("/* CONSTANTS */", "\n".join(constants))
    code = code.replace("/* OLD */", extract(original).replace("fn elastic_next(", "fn old_next(", 1))
    code = code.replace("/* NEW */", extract(current))
    test.write_text(code, encoding="utf-8")
    run_profiles(test, folder)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        launcher_tests = Path(tmp) / "launcher-tests.exe"
        subprocess.run(["rustc", "--edition=2021", "--test", ROOT / "runtime/launcher.rs",
                        "-o", launcher_tests], check=True)
        subprocess.run([launcher_tests], check=True)
        run_profiles(ROOT / "tests/policy.rs", Path(tmp))
        if len(sys.argv) == 2:
            verify(Path(sys.argv[1]).resolve(), Path(tmp))
