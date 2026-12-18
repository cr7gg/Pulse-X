import unittest
from unittest.mock import patch
from tools import setup_windows as setup


class Setup(unittest.TestCase):
    def test_original_missing_six(self):
        self.assertEqual(setup.plan(set(), False, False), [
            "Git.Git", setup.VS_PACKAGE, "Rustlang.Rustup", "OpenJS.NodeJS.24", "pnpm@11"])

    def test_skip_installed(self):
        self.assertEqual(setup.plan({"git", "rustup", "node", "pnpm"}, True, True), [])

    def test_only_pnpm(self):
        self.assertEqual(setup.plan({"git", "rustup", "node"}, True, True), ["pnpm@11"])

    def test_build_tool_flags(self):
        with patch.object(setup.shutil, "which", return_value="winget.exe"):
            args = setup.install_command(setup.VS_PACKAGE)
            self.assertIn("--no-upgrade", args)
            self.assertIn(setup.VC, args[-1])
            self.assertIn("--includeRecommended", args[-1])

    def test_cancel_stops_before_install(self):
        with patch.object(setup, "os") as env, patch.object(setup, "inspect_tools", return_value=(set(), False, False)), patch.object(setup, "yes", return_value=False), patch.object(setup.subprocess, "run") as run:
            env.name = "nt"
            setup.main()
            run.assert_not_called()

    def test_no_winget(self):
        with patch.object(setup.shutil, "which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "App Installer"):
                setup.install_command("Git.Git")
