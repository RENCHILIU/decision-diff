"""Exercise the installer against disposable projects and simulated upgrades."""

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import install


class InstallerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.project = self.base / "sample app"
        self.project.mkdir()
        self.agents = self.project / "AGENTS.md"
        self.receipt = self.project / install.RECEIPT
        self.skill = self.receipt.parent / "SKILL.md"

    def cli(self, *args, success=True, source=install.SOURCE):
        proc = subprocess.run(
            [sys.executable, "-I", str(source / "install.py"), *args,
             "--target", str(self.project)],
            text=True, capture_output=True, cwd=self.base,
        )
        self.assertEqual(proc.returncode == 0, success, proc.stdout + proc.stderr)
        return proc.stdout + proc.stderr

    def snapshot(self):
        return {str(p.relative_to(self.project)): p.read_bytes()
                for p in self.project.rglob("*") if p.is_file()}

    def test_preview_writes_nothing(self):
        out = self.cli("install", "--dry-run")
        self.assertIn("AGENTS.md", out)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_fresh_install_repeat_and_remove(self):
        self.cli("install")
        self.assertEqual(self.agents.read_text().count(install.BEGIN), 1)
        self.assertIn(install.DIRECTORY + "/SKILL.md", self.agents.read_text())
        self.assertEqual(self.skill.read_bytes(),
                         (install.SOURCE / "skills/decision-diff/SKILL.md").read_bytes())
        self.assertTrue((self.receipt.parent / "LICENSE").exists())
        self.assertNotIn(str(self.project), self.receipt.read_text())
        snapshot = self.snapshot()
        self.assertIn("Already up to date", self.cli("install"))
        self.cli("check")
        self.cli("update")
        self.cli("uninstall", "--dry-run")
        self.assertEqual(snapshot, self.snapshot())
        self.cli("uninstall")
        self.assertEqual({}, self.snapshot())

    def test_existing_rules_round_trip(self):
        for data in (b"", b"local", b"local\n", b"local\n\n", b"local\r\nnotes",
                     b"local\r\n\r\n", b"\xef\xbb\xbflocal", "café".encode()):
            with self.subTest(original=data):
                self.agents.write_bytes(data)
                self.cli("install")
                result = self.agents.read_bytes()
                self.assertTrue(result.startswith(data))
                if b"\r\n" in data:
                    self.assertNotIn(b"\n", result.replace(b"\r\n", b""))
                self.cli("uninstall")
                self.assertEqual(self.agents.read_bytes(), data)

    @unittest.skipIf(os.name == "nt", "POSIX permissions")
    def test_file_mode_survives(self):
        self.agents.write_text("Local rules")
        self.agents.chmod(0o640)
        self.cli("install")
        self.assertEqual(0o640, stat.S_IMODE(self.agents.stat().st_mode))

    def test_add_another_client_and_keep_user_text(self):
        self.agents.write_bytes(b"local")
        self.cli("install", "--tool", "codex", "--tool", "devin")
        with self.agents.open("ab") as stream:
            stream.write(b"another rule\n")
        self.cli("install", "--tool", "claude", "--tool", "gemini", "--tool", "copilot")
        self.cli("check")
        for name in set(install.HOSTS.values()):
            self.assertEqual((self.project / name).read_text().count(install.BEGIN), 1)
        self.cli("uninstall")
        self.assertEqual({"AGENTS.md": b"local\nanother rule\n"}, self.snapshot())

    def test_no_default_agents_file_for_explicit_client(self):
        self.cli("install", "--tool", "claude")
        self.cli("install")
        self.assertFalse(self.agents.exists())
        self.assertTrue((self.project / "CLAUDE.md").is_file())

    def test_real_upgrade_preserves_surrounding_instructions(self):
        self.agents.write_bytes(b"# Local\n")
        self.cli("install", "--tool", "agents", "--tool", "claude")
        self.agents.write_bytes(b"Top\n" + self.agents.read_bytes() + b"Bottom\n")
        nxt = self.base / "new version"
        for name in list(install.PAYLOAD.values()) + ["install.py", "templates/instructions.md"]:
            (nxt / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(install.SOURCE / name, nxt / name)
        (nxt / "VERSION").write_text("999.0.0\n")
        (nxt / "templates/instructions.md").write_text("New rule.\n")
        (nxt / "skills/decision-diff/SKILL.md").write_text("New review.\n")
        before = self.snapshot()
        self.assertIn("Update available", self.cli("check", source=nxt, success=False))
        self.cli("update", "--dry-run", source=nxt)
        self.assertEqual(before, self.snapshot())
        self.cli("update", source=nxt)
        self.cli("check", source=nxt)
        self.assertEqual("New review.\n", self.skill.read_text())
        self.assertIn("New rule.", (self.project / "CLAUDE.md").read_text())
        self.assertIn("New rule.", self.agents.read_text())
        self.assertIn("older", self.cli("update", success=False))
        self.cli("uninstall", source=nxt)
        self.assertEqual(self.agents.read_bytes(), b"Top\n# Local\nBottom\n")

    def test_modified_block_or_skill_is_never_overwritten(self):
        self.cli("install")
        for path in (self.agents, self.skill):
            original = path.read_bytes()
            path.write_bytes(original.replace(b"Decision Diff", b"Local review"))
            snapshot = self.snapshot()
            for action in ("install", "update", "check", "uninstall"):
                self.cli(action, success=False)
                self.assertEqual(snapshot, self.snapshot())
            path.write_bytes(original)

    def test_missing_installed_host_stops_multi_file_update(self):
        self.cli("install", "--tool", "codex", "--tool", "gemini")
        (self.project / "GEMINI.md").unlink()
        before = self.snapshot()
        self.cli("uninstall", success=False)
        self.assertEqual(before, self.snapshot())

    def test_conflicting_markers_write_nothing(self):
        for marker in (install.BEGIN, install.END, install.BEGIN * 2):
            self.agents.write_text(marker)
            self.cli("install", "--tool", "agents", "--tool", "claude", success=False)
            self.assertEqual({"AGENTS.md": marker.encode()}, self.snapshot())

    def test_existing_unowned_skill_is_preserved(self):
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text("my version")
        self.cli("install", success=False)
        self.assertEqual(self.skill.read_text(), "my version")
        self.assertFalse(self.agents.exists())

    def test_symlinks_are_rejected(self):
        outside = self.base / "untouched"
        outside.mkdir()
        parent = self.project / ".agents"
        try:
            parent.symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        self.cli("install", success=False)
        self.assertFalse(self.agents.exists())
        self.assertEqual(list(outside.iterdir()), [])
        parent.unlink()
        self.agents.symlink_to(outside / "dangling")
        self.cli("install", success=False)
        self.assertFalse((outside / "dangling").exists())

    def test_receipt_cannot_add_arbitrary_file_paths(self):
        self.cli("install")
        data = json.loads(self.receipt.read_text())
        data["hosts"]["../outside"] = data["hosts"]["AGENTS.md"]
        self.receipt.write_text(json.dumps(data))
        before = self.snapshot()
        self.cli("uninstall", success=False)
        self.assertEqual(before, self.snapshot())

    def test_no_receipt_and_invalid_text(self):
        for command in ("check", "update", "uninstall"):
            self.cli(command, success=False)
        self.agents.write_bytes(b"\x00\xff")
        self.cli("install", success=False)
        self.assertFalse(self.receipt.exists())

    def test_concurrent_edit_causes_rollback(self):
        changes, _ = install.plan(self.project, "install", None)
        self.agents.write_bytes(b"work in progress")
        with self.assertRaises(install.Conflict):
            install.apply(self.project, changes)
        self.assertEqual({"AGENTS.md": b"work in progress"}, self.snapshot())

    def test_partial_failure_rolls_back_files(self):
        self.agents.write_bytes(b"original")
        changes, _ = install.plan(self.project, "install", None)
        real_replace = install.replace

        def fail_on_receipt(root, name, before, after):
            if name == install.RECEIPT:
                raise OSError("simulated write failure")
            real_replace(root, name, before, after)

        with patch.object(install, "replace", fail_on_receipt), self.assertRaises(OSError):
            install.apply(self.project, changes)
        self.assertEqual({"AGENTS.md": b"original"}, self.snapshot())


if __name__ == "__main__":
    unittest.main()
