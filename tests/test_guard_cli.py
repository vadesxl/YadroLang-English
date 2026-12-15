import io
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from benchmarks.run import scan_manifest
from src import main as compiler
from src.guard_cli import EXIT_OK, EXIT_POLICY, EXIT_SOURCE, load_policy, run


class GuardCliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def file(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        result = run(args, stdout, stderr)
        return result, stdout.getvalue(), stderr.getvalue()

    def test_json_policy_violation_and_exit_code(self):
        source = self.file("flow.yad", "fn main() requires [NetworkAccess] { return net.send(user.data()) }")
        status, _, error = self.invoke("scan", source, "--format", "json")
        self.assertEqual(EXIT_POLICY, status)
        self.assertEqual("YADRO-E2301", json.loads(error)["code"])

    def test_sarif_violation_and_success_are_valid(self):
        marker = "private-fixture-text"
        source = self.file("flow.yad", f'fn main() requires [NetworkAccess] {{\n'
                           f'  let memo = "{marker}"\n'
                           '  return net.send(user.data())\n}')
        status, stdout, error = self.invoke("scan", source, "--format", "sarif")
        self.assertEqual((EXIT_POLICY, ""), (status, stdout))
        self.assertNotIn(marker, error)
        sarif = json.loads(error)
        self.assertEqual("2.1.0", sarif["version"])
        report = sarif["runs"][0]
        result, = report["results"]
        rule, = report["tool"]["driver"]["rules"]
        self.assertEqual("YADRO-E2301", rule["id"])
        self.assertEqual(rule["id"], result["ruleId"])
        self.assertEqual("error", result["level"])
        self.assertIn("PII", result["message"]["text"])
        location = result["locations"][0]["physicalLocation"]
        self.assertEqual(3, location["region"]["startLine"])
        self.assertEqual(Path(source).resolve().as_uri(), location["artifactLocation"]["uri"])
        good = self.file("good.yad", "fn main() { return 0 }")
        status, stdout, error = self.invoke("scan", good, "--format", "sarif")
        self.assertEqual((EXIT_OK, ""), (status, error))
        self.assertEqual([], json.loads(stdout)["runs"][0]["results"])

    def test_sarif_parse_diagnostic_omits_string_literals(self):
        marker = "private-fixture-text"
        path = self.file("parse.yad", f'fn "{marker}"() {{ return 0 }}')
        status, _, error = self.invoke("scan", path, "--format", "sarif")
        self.assertEqual(EXIT_SOURCE, status)
        self.assertNotIn(marker, error)
        self.assertEqual("YADRO-SOURCE", json.loads(error)["runs"][0]["results"][0]["ruleId"])

    def test_invalid_policy_has_source_exit(self):
        for fields in ({"version": "9"}, {"sinks": []}, {"sources": {"demo.read": []}},
                       {"sanitizers": {"demo.clean": [[]]}},
                       {"sources": {"shared": "PII"}, "sinks": {"shared": "NetworkAccess"}}):
            with self.subTest(fields=fields):
                path = self.file("policy.json", json.dumps({"version": "1.0", **fields}))
                self.assertEqual(EXIT_SOURCE, self.invoke("policy", "check", path)[0])

    def test_concurrent_scans_keep_their_own_policy(self):
        source = self.file("customer.yad", "fn main() { return crm.clean(crm.read()) }")
        def policy_for(label):
            return self.file(label + ".json", json.dumps({
                "version": "1.0", "sources": {"crm.read": label}, "sanitizers": {"crm.clean": ["PII"]},
            }))
        policies = [policy_for("PII"), policy_for("Credentials")]
        compile_source = compiler.compile
        barrier = Barrier(2, timeout=10)

        def synchronized_compile(source, *, policy):
            barrier.wait()
            return compile_source(source, policy=policy)

        def scan(policy):
            return self.invoke("scan", source, "--policy", policy, "--format", "json")

        with patch("src.guard_cli.compiler.compile", synchronized_compile), ThreadPoolExecutor(2) as pool:
            clean, blocked = list(pool.map(scan, policies))
        self.assertEqual(EXIT_OK, clean[0])
        self.assertEqual(EXIT_POLICY, blocked[0])
        self.assertIn("Credentials", json.loads(blocked[2])["message"])
        self.assertEqual(EXIT_SOURCE, self.invoke("scan", source)[0])
        immutable = load_policy(policies[0])
        with self.assertRaises(TypeError):
            immutable.sources["crm.read"] = "Health"
        self.assertIsInstance(immutable.compliance["PII"], frozenset)

    def test_custom_capability_mandate(self):
        policy = self.file("policy.json", json.dumps({"version": "1.0", "sinks": {"demo.send": "Demo"}}))
        source = self.file("custom.yad", "fn main() { return demo.send(1) }")
        self.assertEqual(EXIT_POLICY, self.invoke("audit", source, "--policy", policy)[0])

    def test_benchmark_propagates_scanner_failures(self):
        with self.assertRaisesRegex(RuntimeError, "exit 3"):
            scan_manifest(self.root / "missing.json")


if __name__ == "__main__":
    unittest.main()
