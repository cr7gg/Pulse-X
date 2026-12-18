"""Build the patched VODKA Windows portable package in a new directory."""
# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from prepare import ROOT, prepare
from setup_windows import add_paths


def package(tree, output):
    folder = tree / "dist" / "vodka-win64"
    for name in ("Pulse-X.exe", "vodka.exe", "vodka-launcher.exe"):
        with (folder / name).open("rb") as exe:
            if exe.read(2) != b"MZ":
                raise ValueError(f"Missing Windows executable signature in {name}")
    if not any(p.stat().st_size for p in (folder / "shader-replace").rglob("*.dxil")):
        raise ValueError("No compiled shaders found")
    output.mkdir(parents=True, exist_ok=False)
    release = output / "Pulse-X-win64.zip"
    source = output / "Pulse-X-source.zip"
    with zipfile.ZipFile(release, "x", zipfile.ZIP_DEFLATED) as z:
        for item in sorted(folder.rglob("*")):
            if item.is_file():
                z.write(item, item.relative_to(folder).as_posix())
        for extra in ("Play-Pulse-X.cmd", "PULSE-X.md"):
            z.write(tree / extra, extra)
    # Archive exactly the staged checkout, excluding caches and build outputs.
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=tree).decode("utf-8")
    with zipfile.ZipFile(source, "x", zipfile.ZIP_DEFLATED) as z:
        for name in files.split("\0"):
            if name:
                z.write(tree / name, name)
        # Also ship the exact launcher build/packaging scripts, with no user files.
        for script in ("windows.py", "prepare.py", "verify.py", "setup_windows.py"):
            z.write(ROOT / "tools" / script, "pulse-build/tools/" + script)
        for source_file in ("runtime/launcher.rs", "runtime/pulse_x.rs", "runtime/Play-Pulse-X.cmd",
                            "tests/policy.rs", "tests/comparison.rs.in", "PULSE-X.md",
                            "Build-Windows.cmd", "README.md", "LICENSE"):
            z.write(ROOT / source_file, "pulse-build/" + source_file)
    sums = []
    for archive in (release, source):
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None:
                raise ValueError("ZIP integrity check failed")
        digest = hashlib.sha256()
        with archive.open("rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(block)
        sums.append(digest.hexdigest() + "  " + archive.name)
    (output / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    print("Built and packaged:", release)


def build():
    if os.name != "nt":
        raise ValueError("This build requires Windows x64 with MSVC and the Windows SDK.")
    add_paths()
    missing = [name for name in ("git", "rustup", "rustc", "cargo", "node", "pnpm")
               if not shutil.which(name)]
    if missing:
        raise ValueError("Run Setup-Windows.cmd. Missing tools on PATH: " + ", ".join(missing))
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        raise ValueError("PowerShell is required")
    tree = ROOT / "out" / "build"
    output = ROOT / "out" / "release"
    if output.exists() or tree.exists():
        raise ValueError("Use a fresh extraction or move the previous out folder first.")
    prepare(tree)
    print("Running Rust tests with adaptive and original thresholds...", flush=True)
    subprocess.run([sys.executable, ROOT / "tools/verify.py", tree], cwd=ROOT, check=True)
    subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File",
                    tree / "scripts/build-release.ps1", "-AllowDirty", "-SkipInstaller"],
                   cwd=tree, check=True)
    portable = tree / "dist" / "vodka-win64"
    launcher = portable / "Pulse-X.exe"
    subprocess.run(["rustc", "--edition=2021", "-O", "pulse_launcher.rs", "-o", launcher],
                   cwd=tree, check=True)
    subprocess.run([launcher, "--check"], cwd=portable, check=True)
    package(tree, output)


if __name__ == "__main__":
    try:
        build()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit("Build stopped. " + str(exc))
