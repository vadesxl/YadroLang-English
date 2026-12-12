"""Time the source compiler, ethics analyzer and MCP scanner."""

import argparse
import io
import json
import math
import platform
import statistics
import tempfile
import time
from pathlib import Path

from src.ethics import EthicalAnalyzer
from src.lexer import Lexer
from src.main import compile
from src.mcp_guard_v2 import EXIT_OK
from src.mcp_guard_v2 import run as run_mcp
from src.syntax import Parser

SOURCE = """fn helper(x) { if x > 2 { return x * 2 } else { return x + 1 } }
fn main() { let n = 7 while n < 9 { n = n + 1 } return helper(n) }"""
ETHICS = """fn helper(x) { return x + 1 }
fn main() { let p = user.data() let q = anonymize(p) return helper(q) }"""
MCP = {
    "version": "1.0",
    "tools": [
        {"name": "crm.read", "labels": ["PII"]},
        {"name": "privacy.redact", "sanitizes": ["PII"]},
        {"name": "net.send", "capabilities": ["NetworkAccess"]},
    ],
    "flows": [["crm.read", "privacy.redact"], ["privacy.redact", "net.send"]],
}


def measure(function, rounds):
    durations = []
    for _ in range(rounds):
        start = time.perf_counter_ns()
        function()
        durations.append((time.perf_counter_ns() - start) / 1_000_000)
    return {
        "median_ms": round(statistics.median(durations), 4),
        "p95_ms": round(sorted(durations)[math.ceil(rounds * 0.95) - 1], 4),
        "rounds": rounds,
    }


def analyze():
    program = Parser(Lexer(ETHICS).tokens()).parse()
    EthicalAnalyzer().check(program)


def scan_manifest(path):
    stdout, stderr = io.StringIO(), io.StringIO()
    status = run_mcp(["scan", str(path)], stdout, stderr)
    if status != EXIT_OK:
        detail = stderr.getvalue().strip() or stdout.getvalue().strip()
        raise RuntimeError(f"MCP benchmark scan failed (exit {status}): {detail}")


def compare(result, baseline):
    keys = ("schema", "workload", "python", "platform")
    mismatches = [key for key in keys if result.get(key) != baseline.get(key)]
    if mismatches:
        return {"comparable": False, "different_fields": mismatches}
    changes = {}
    for name in ("compile", "ethical_analysis", "mcp_scan"):
        changes[name] = {}
        for metric in ("median_ms", "p95_ms"):
            old = baseline[name][metric]
            if old <= 0 or baseline[name]["rounds"] != result[name]["rounds"]:
                return {"comparable": False, "different_fields": [name]}
            changes[name][metric] = round(100 * (result[name][metric] - old) / old, 2)
    return {"comparable": True, "change_percent": changes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        manifest = Path(directory) / "manifest.json"
        manifest.write_text(json.dumps(MCP), encoding="utf-8")
        result = {
            "schema": "yadro-benchmark-1.0",
            "workload": "compiler-ethics-mcp-v2",
            "python": platform.python_version(),
            "platform": platform.platform(),
            "compile": measure(lambda: compile(SOURCE), 40),
            "ethical_analysis": measure(analyze, 80),
            "mcp_scan": measure(lambda: scan_manifest(manifest), 120),
        }
    if args.baseline:
        result["comparison"] = compare(result, json.loads(args.baseline.read_text(encoding="utf-8")))
    encoded = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)


if __name__ == "__main__":
    main()
