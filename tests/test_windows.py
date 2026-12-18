import sys
from pathlib import Path
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from windows import package
from prepare import git


class Packaging(unittest.TestCase):
    def test_package_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "build"
            git("init", "-q", tree)
            for item in ["PULSE-X.md", "Play-Pulse-X.cmd", "crates/test.rs"]:
                (tree / item).parent.mkdir(parents=True, exist_ok=True)
                (tree / item).write_text("test fixture")
            git("add", ".", cwd=tree)
            folder = tree / "dist/vodka-win64"
            shaders = folder / "shader-replace"
            shaders.mkdir(parents=True)
            output = Path(tmp) / "release"
            for item in ["Pulse-X.exe", "vodka.exe", "vodka-launcher.exe"]:
                (folder / item).write_bytes(b"MZ fixture")
            with self.assertRaisesRegex(ValueError, "shaders"):
                package(tree, output)
            (shaders / "test.dxil").write_bytes(b"fixture")
            package(tree, output)
            with zipfile.ZipFile(output / "Pulse-X-win64.zip") as release:
                self.assertEqual(set(release.namelist()), {"Pulse-X.exe","vodka.exe","vodka-launcher.exe",
                    "shader-replace/test.dxil","PULSE-X.md","Play-Pulse-X.cmd"})
            with zipfile.ZipFile(output / "Pulse-X-source.zip") as source:
                self.assertIn("pulse-build/runtime/launcher.rs", source.namelist())
                self.assertIn("pulse-build/tools/windows.py", source.namelist())
                self.assertIn("crates/test.rs", source.namelist())
                self.assertFalse(any(n.endswith(".exe") for n in source.namelist()))
            self.assertEqual(len((output / "SHA256SUMS.txt").read_text().splitlines()), 2)
