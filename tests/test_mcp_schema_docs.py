import json
import re
import tempfile
import unittest
from io import StringIO
from pathlib import Path

from src import mcp_guard_v2 as scanner

DOCUMENT = Path(__file__).resolve().parents[1] / "MCP_SCHEMA.md"


class DocumentedMCPSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = DOCUMENT.read_text(encoding="utf-8")

    def section(self, heading):
        return self.doc.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]

    def write_manifest(self, directory, manifest):
        path = Path(directory) / "manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        return path

    def scan(self, path):
        stdout = StringIO()
        stderr = StringIO()
        status = scanner.run(["scan", str(path), "--format", "json"], stdout, stderr)
        self.assertEqual("", stderr.getvalue())
        return status, json.loads(stdout.getvalue())

    def test_field_tables_match_supported_keys(self):
        for section, keys in (
            ("Manifest fields", scanner.ROOT_KEYS),
            ("Tool fields", scanner.TOOL_KEYS),
            ("Policy fields", scanner.POLICY_KEYS),
        ):
            with self.subTest(section=section):
                documented = set(re.findall(r"(?m)^\| `(\w+)` \|", self.section(section)))
                self.assertEqual(keys, documented)

    def test_vocabularies_and_bounds_match_scanner(self):
        for row, values in (("Labels", scanner.LABELS), ("Capabilities", scanner.CAPABILITIES)):
            with self.subTest(row=row):
                match = re.search(rf"(?m)^\| {row} \| (.+) \|$", self.doc)
                self.assertIsNotNone(match)
                self.assertEqual(values, set(re.findall(r"`(\w+)`", match.group(1))))

        documented = dict(re.findall(r"(?m)^\| ([^|]+) \| (\d+) \|$", self.section("Input and output bounds")))
        self.assertEqual(
            {item: int(limit) for item, limit in documented.items()},
            {
                "Manifest bytes": scanner.MAX_BYTES,
                "Tools": scanner.MAX_TOOLS,
                "Flow edges": scanner.MAX_FLOWS,
                "Characters per tool name": scanner.MAX_NAME,
                "Items per label or capability array": scanner.MAX_VALUES,
                "Findings": scanner.MAX_FINDINGS,
            },
        )

    def test_policy_defaults_match_documented_threshold(self):
        match = re.search(r"`max_capabilities_per_tool`.*Defaults to (\d+)", self.section("Policy fields"))
        self.assertIsNotNone(match)
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_manifest(directory, {"version": "1.0", "tools": []})
            tools, edges, policy = scanner.load(path)
        self.assertEqual(({}, []), (tools, edges))
        self.assertEqual(scanner.CAPABILITIES, policy["privileged_capabilities"])
        self.assertEqual(int(match.group(1)), policy["max_capabilities_per_tool"])

    def test_documented_manifest_and_finding_codes(self):
        example = self.section("Example manifest")
        match = re.search(r"```json\n(.*?)\n```", example, re.DOTALL)
        self.assertIsNotNone(match)
        manifest = json.loads(match.group(1))
        with tempfile.TemporaryDirectory() as directory:
            status, report = self.scan(self.write_manifest(directory, manifest))
            self.assertEqual(scanner.EXIT_OK, status)
            self.assertEqual([], report["findings"])
            self.assertEqual(["read"], report["summary"]["roots"])
            manifest["tools"][1]["sanitizes"] = []
            manifest["policy"]["max_capabilities_per_tool"] = 1
            status, report = self.scan(self.write_manifest(directory, manifest))
        codes = re.findall(r"(?m)^- `(YADRO-MCP-\d+)`", self.section("Findings and exit codes"))
        self.assertEqual(scanner.EXIT_POLICY, status)
        self.assertEqual(codes, [finding["code"] for finding in report["findings"]])
        self.assertEqual(["deliver"] * len(codes), [finding["tool"] for finding in report["findings"]])


class MachineSchemaTests(unittest.TestCase):
    def test_published_shape_matches_scanner(self):
        from src import mcp_guard_v2 as scanner

        path = Path(__file__).resolve().parents[1] / "spec" / "mcp-manifest.schema.json"
        fields = json.loads(path.read_text(encoding="utf-8"))["properties"]
        tools = fields["tools"]["items"]["properties"]
        policy = fields["policy"]["properties"]
        self.assertEqual(scanner.ROOT_KEYS, fields.keys())
        self.assertEqual(scanner.TOOL_KEYS, tools.keys())
        self.assertEqual(scanner.POLICY_KEYS, policy.keys())
        self.assertEqual(scanner.LABELS, set(tools["labels"]["items"]["enum"]))
        self.assertEqual(scanner.CAPABILITIES, set(tools["capabilities"]["items"]["enum"]))
        self.assertEqual(scanner.MAX_TOOLS, fields["tools"]["maxItems"])
        self.assertEqual(scanner.MAX_FLOWS, fields["flows"]["maxItems"])
        self.assertEqual(scanner.MAX_NAME, tools["name"]["maxLength"])
