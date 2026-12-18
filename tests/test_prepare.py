# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from tools import prepare as p

# Small synthetic shape fixture. This is not a copy of the upstream checkout.
EXAMPLE = """fn elastic_next(
    target: u64,
) -> u64 {
    if refused > 0 && card.saturating_sub(room) + ELASTIC_STEP <= target && budget <= most {
        return bigger();
    }
    if budget > base && (quiet || card > target) {
        let occupied = used.div_ceil(ELASTIC_STEP);
        return budget.saturating_sub(ELASTIC_STEP).max(occupied);
    }
    budget
}

fn unrelated() { let x = card > target; }
"""


class Preparation(unittest.TestCase):
    def test_narrow_change(self):
        out = p.patch_pager(EXAMPLE)
        self.assertEqual(out.count("pulse_x::limits(target)"), 1)
        self.assertEqual(out.count("pulse_x_limits.grow"), 1)
        self.assertEqual(out.count("pulse_x_limits.trim"), 1)
        self.assertIn("fn unrelated() { let x = card > target; }", out)
        self.assertIn("used.div_ceil(ELASTIC_STEP)", out)
        self.assertIn(p.HOOK, out)

    def test_reject_drift(self):
        for old in ["target: u64", "ELASTIC_STEP <=", "card > target",
                    "used.div_ceil(ELASTIC_STEP)", "fn elastic_next"]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                p.patch_pager(EXAMPLE.replace(old, "unexpected"))

    def test_reject_reapply(self):
        with self.assertRaises(ValueError):
            p.patch_pager(p.patch_pager(EXAMPLE))

    def test_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                p.prepare(Path(tmp))

    def test_full_git_path_on_local_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "base"
            work = Path(tmp) / "work with spaces"
            p.git("init", "-q", source)
            (source / p.GPU).mkdir(parents=True)
            (source / p.PAGER).write_text(EXAMPLE)
            p.git("add", ".", cwd=source)
            p.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                  "commit", "-qm", "fixture", cwd=source)
            revision = p.git("rev-parse", "HEAD", cwd=source)
            with patch.object(p, "COMMIT", revision):
                p.prepare(work, source)
            paths = p.git("diff", "--cached", "--name-only", cwd=work).splitlines()
            self.assertEqual(set(paths), {f.as_posix() for f in p.FILES})
            self.assertEqual((source / p.PAGER).read_text(), EXAMPLE)
            self.assertEqual(p.git("branch", "--show-current", cwd=work), "pulse-x-auto")
            self.assertEqual((work / p.MODULE).read_bytes(), (p.ROOT / "runtime/pulse_x.rs").read_bytes())
            self.assertEqual(p.git("status", "--porcelain", cwd=source), "")

    def test_unknown_revision_is_rejected(self):
        with patch.object(p, "git", return_value="unexpected"):
            with self.assertRaisesRegex(ValueError, "revision"):
                p.apply(Path("unused"))
