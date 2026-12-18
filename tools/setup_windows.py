"""Interactive Windows prerequisite check. No package installation without consent."""
# SPDX-License-Identifier: GPL-3.0-or-later
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VS_PACKAGE = "Microsoft.VisualStudio.2022.BuildTools"
VC = "Microsoft.VisualStudio.Workload.VCTools"
RUST = ("rustup", "rustc", "cargo")


def add_paths():
    """Use common install locations for this process and its children only."""
    folders = []
    for key, suffixes in (
        ("CARGO_HOME", ["bin"]),
        ("USERPROFILE", [".cargo/bin"]),
        ("ProgramFiles", ["Git/cmd", "nodejs"]),
        ("ProgramFiles(x86)", ["Git/cmd", "nodejs"]),
        ("LOCALAPPDATA", ["Programs/Git/cmd", "Programs/nodejs", "Microsoft/WindowsApps", "pnpm"]),
        ("APPDATA", ["npm"]),
        ("PNPM_HOME", [""]),
    ):
        if os.environ.get(key):
            folders.extend(Path(os.environ[key]) / suffix for suffix in suffixes)
    entries = os.environ.get("PATH", "").split(os.pathsep)
    for folder in folders:
        if folder.is_dir() and str(folder) not in entries:
            entries.append(str(folder))
    os.environ["PATH"] = os.pathsep.join(entries)


def query(args):
    result = subprocess.run(args, capture_output=True, text=True, errors="replace")
    return result.stdout.strip() if not result.returncode else ""


def compiler():
    base = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    vswhere = base / "Microsoft Visual Studio/Installer/vswhere.exe"
    vc = bool(shutil.which("cl.exe"))
    if vswhere.is_file() and not vc:
        vc = bool(query([str(vswhere), "-latest", "-products", "*", "-requires",
                         "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                         "-property", "installationPath"]))
    kits = base / "Windows Kits/10/bin"
    shaders = any(kits.glob("*/x64/dxc.exe")) or bool(shutil.which("dxc.exe"))
    if os.environ.get("DXC"):
        shaders = bool(shutil.which(os.environ["DXC"]))
    return vc, shaders


def plan(found, vc, dxc):
    packages = []
    if "git" not in found:
        packages.append("Git.Git")
    if not vc:
        packages.append(VS_PACKAGE)
    if "rustup" not in found:
        packages.append("Rustlang.Rustup")
    if "node" not in found:
        packages.append("OpenJS.NodeJS.24")
    if "pnpm" not in found:
        packages.append("pnpm@11")
    return packages


def install_command(package):
    if package == "pnpm@11":
        npm = shutil.which("npm.cmd")
        if not npm:
            raise RuntimeError("npm.cmd was not found. Reopen setup after installing Node.js 24 with npm.")
        return [npm, "install", "--global", "pnpm@11"]
    manager = shutil.which("winget.exe")
    if not manager:
        raise RuntimeError("Install or update App Installer from Microsoft Store, then reopen setup.")
    args = [manager, "install", "--exact", "--id", package, "--source", "winget", "--no-upgrade"]
    if package == VS_PACKAGE:
        args += ["--override", "--wait --norestart --add " + VC + " --includeRecommended"]
    return args


def yes(message):
    return input(message + " [y/N] ").strip().lower() in ("y", "yes")


def inspect_tools():
    add_paths()
    found = {k for k in ("git", *RUST, "node", "pnpm") if shutil.which(k)}
    vc, dxc = compiler()
    print("\nPrerequisite check")
    for key in ("git", *RUST, "node", "pnpm"):
        print("  %-24s %s" % (key, "found" if key in found else "missing"))
    for name, ok in (("Microsoft C++ x64", vc), ("DXC shader compiler", dxc)):
        print("  %-24s %s" % (name, "found" if ok else "not detected"))
    return found, vc, dxc


def main():
    if os.name != "nt":
        raise RuntimeError("Run this setup on Windows 11 x64.")
    if sys.version_info < (3, 10):
        raise RuntimeError("Install Python 3.10 or newer first.")
    found, vc, dxc = inspect_tools()
    packages = plan(found, vc, dxc)
    if packages:
        print("\nProposed installs: " + ", ".join(packages))
        print("WinGet installs system tools. npm installs pnpm 11 globally if needed.")
        print("Rustup supplies cargo and rustc. Keep its default Windows MSVC toolchain.")
        print("For Visual Studio, select Desktop development with C++ and the Windows SDK.")
        print("Build tools can take several GB. Review the installer prompts.")
        if not yes("Install these missing tools now?"):
            print("Cancelled. No installations requested.")
            return
        for pkg in packages:
            add_paths()
            args = install_command(pkg)
            print("\nInstalling " + pkg + "...", flush=True)
            code = subprocess.run(args, cwd=ROOT).returncode
            if code:
                raise RuntimeError(f"{pkg} returned {code}. See the installer message above. "
                                   "If already installed, check PATH or modify the installation. "
                                   "Restart Windows if requested, then run setup again.")
        found, vc, dxc = inspect_tools()
    if not vc or not dxc:
        raise RuntimeError("In Visual Studio Installer choose Modify, select Desktop development "
                           "with C++ and a current Windows 11 SDK, install, then retry.")
    missing = [k for k in ("git", *RUST, "node", "pnpm") if k not in found]
    if missing:
        raise RuntimeError("Still missing: " + ", ".join(missing) + ". Reopen setup in a new Windows session.")
    for key, major in (("node", 24), ("pnpm", 11)):
        version = query([shutil.which(key), "--version"])
        print(key, version)
        if not re.match(r"^v?" + str(major) + r"\.", version):
            raise RuntimeError(f"Select {key} {major} for this build. Existing versions were left intact.")
    for key in ("git", *RUST):
        version = query([shutil.which(key), "--version"])
        if not version:
            raise RuntimeError(f"{key} was found but did not report its version. Check its installation.")
        print(version.splitlines()[0])
    print("\nChecks passed. A build downloads upstream source and compiles it locally.")
    if yes("Start the experimental Windows build now?"):
        subprocess.run([sys.executable, str(ROOT / "tools/windows.py")], cwd=ROOT, check=True)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt, OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit("Setup stopped. " + str(exc))
