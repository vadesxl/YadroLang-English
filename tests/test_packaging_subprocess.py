import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class PackagingSubprocessTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "src.guard_cli", *args], text=True, capture_output=True, check=False)

    def test_version_entry_point(self):
        result = self.run_cli("--version")
        self.assertEqual(0, result.returncode)
        self.assertIn("2.2.0", result.stdout)

    def test_type_error_is_source_error_not_internal(self):
        path = self.root / "sample.yad"
        path.write_text("fn main() { return true + 1 }", encoding="utf-8")
        result = self.run_cli("scan", path, "--format", "json")
        self.assertEqual(3, result.returncode)
        self.assertIn("YADRO-T", json.loads(result.stderr)["message"])

    def test_unknown_and_builtin_collision_policy_fail_closed(self):
        cases = [
            {"version":"1.0", "unknown":{}},
            {"version":"1.0", "sources":{"user.data":"PII"}},
        ]
        for data in cases:
            policy = self.root / "policy.json"; policy.write_text(json.dumps(data), encoding="utf-8")
            result = self.run_cli("policy", "check", str(policy))
            self.assertEqual(3, result.returncode)

if __name__ == "__main__": unittest.main()
