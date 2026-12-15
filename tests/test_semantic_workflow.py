import re
import unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
VERSION_PIN = r"[0-9a-f]{40} # v[0-9]+\.[0-9]+\.[0-9]+"
RELEASE_CHECKS = {
    "compiler": "run.yml",
    "regression": "unit-tests.yml",
    "native-abi": "native-abi.yml",
    "parity": "semantic-parity.yml",
    "benchmarks": "benchmarks.yml",
    "package": "package-smoke.yml",
}


class SemanticWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (WORKFLOWS / "semantic-parity.yml").read_text(encoding="utf-8")

    def test_counterpart_pin_is_immutable_sha(self):
        match = re.search(r"(?m)^  COUNTERPART_PIN: ([0-9a-f]{40})$", self.text)
        self.assertIsNotNone(match)

    def test_python_is_explicitly_provisioned(self):
        self.assertRegex(self.text, f"actions/setup-python@{VERSION_PIN}")
        self.assertIn('python-version: "3.11"', self.text)
        self.assertNotIn("shell: python", self.text)

    def test_credentials_and_permissions_are_read_only(self):
        self.assertEqual(2, self.text.count("persist-credentials: false"))
        self.assertIn("permissions:\n  contents: read", self.text)
        self.assertNotRegex(self.text, r"contents:\s*write")

    def test_required_snapshot_check_runs_on_every_pull_request(self):
        triggers = self.text.split("  schedule:\n", 1)[0]
        self.assertIn("\n  pull_request:\n  push:\n    branches: [main]\n", triggers)
        self.assertNotRegex(triggers, r"(?m)^    paths(?:-ignore)?:")

    def test_snapshot_and_freshness_have_separate_jobs(self):
        self.assertIn("snapshot-parity:", self.text)
        self.assertIn("pin-freshness:", self.text)
        self.assertIn("git ls-remote", self.text)
        self.assertIn("::warning", self.text)


class ReleaseWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")

    def test_release_uses_all_reusable_checks(self):
        release_job = self.release.split("\n  release:\n", 1)[1]
        needs = re.search(r"(?m)^    needs: \[([^\]]+)\]$", release_job)
        self.assertIsNotNone(needs)
        self.assertEqual(set(needs.group(1).split(", ")), {"release-ref", *RELEASE_CHECKS})
        for job, workflow in RELEASE_CHECKS.items():
            with self.subTest(job=job):
                self.assertIn(
                    f"  {job}:\n    needs: release-ref\n    uses: ./.github/workflows/{workflow}",
                    self.release,
                )
                check = (WORKFLOWS / workflow).read_text(encoding="utf-8")
                self.assertIn("\n  workflow_call:", check)
                self.assertIn("ref: ${{ github.sha }}", check)

    def test_release_publishes_the_smoke_tested_artifact_from_the_tag_sha(self):
        package = (WORKFLOWS / "package-smoke.yml").read_text(encoding="utf-8")
        self.assertIn("artifact-ids: ${{ needs.build.outputs.artifact-id }}", package)
        self.assertIn("artifact-ids: ${{ needs.package.outputs.artifact-id }}", self.release)
        self.assertIn('test "$(cat SOURCE_COMMIT)" = "$GITHUB_SHA"', self.release)
        self.assertIn('[[ "$tag_sha" != "$GITHUB_SHA" ]]', self.release)
        self.assertIn('gh release create "$GITHUB_REF_NAME" --verify-tag --target "$GITHUB_SHA"', self.release)
        self.assertIn("sha256sum --check SHA256SUMS", self.release)

    def test_third_party_actions_are_versioned_sha_pins(self):
        for workflow in WORKFLOWS.glob("*.yml"):
            with self.subTest(workflow=workflow.name):
                self.assertNotRegex(workflow.name, r"^release-v")
                contents = workflow.read_text(encoding="utf-8")
                self.assertIn("\npermissions:\n  contents: read\n", contents)
                expected_writes = {
                    "release.yml": ["contents: write"],
                    "scorecard.yml": ["security-events: write", "id-token: write"],
                }.get(workflow.name, [])
                self.assertEqual(re.findall(r"(?m)^\s+(\w[\w-]*: write)$", contents), expected_writes)
                for action in re.findall(r"(?m)^\s*-? ?uses: (.+)$", contents):
                    if not action.startswith("./"):
                        self.assertRegex(action, f"^[^@]+@{VERSION_PIN}$")
