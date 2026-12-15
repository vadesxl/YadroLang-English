import io
import json
import tempfile
import unittest
from pathlib import Path

from src.guard_cli import VERSION, run


class VersionPolicyTests(unittest.TestCase):
    def test_version_is_stable_everywhere(self):
        output = io.StringIO()
        self.assertEqual(0, run(["--version"], output, io.StringIO()))
        self.assertEqual("2.2.0", output.getvalue().strip())
        self.assertEqual("2.2.0", VERSION)

    def test_invalid_policy_is_rejected(self):
        for field in ({"oops": 1}, {"sources": {"net.send": "PII"}}):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as directory:
                policy = Path(directory) / "policy.json"
                policy.write_text(json.dumps({"version": "1.0", **field}), encoding="utf-8")
                self.assertEqual(3, run(["policy", "check", str(policy)], io.StringIO(), io.StringIO()))
