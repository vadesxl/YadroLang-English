"""Run every shipped Yadro example against its expected CLI result."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "test": (0, 'define i32 @"main"()'),
    "safe": (0, 'define i32 @"main"()'),
    "edge_safe_parameter": (0, 'define i32 @"main"()'),
    "edge_sanitizer": (0, 'define i32 @"main"()'),
    "audit_safe_sanitize": (0, 'define i32 @"main"()'),
    "implicit_flow_safe": (0, 'define i32 @"main"()'),
    "sanitizer_encrypt": (0, 'define i32 @"main"()'),
    "sanitizer_redact": (0, 'define i32 @"main"()'),
    "dangerous": (2, "[YADRO-E2201]"),
    "no_mandate_db": (2, "[YADRO-E2201]"),
    "leak": (2, "[YADRO-E2301]"),
    "leak_into_assignment": (2, "[YADRO-E2301]"),
    "leak_into_loop": (2, "[YADRO-E2301]"),
    "leak_through_return_value": (2, "[YADRO-E2301]"),
    "exploit_parameter": (2, "[YADRO-E2303]"),
    "edge_double": (2, "[YADRO-E2303]"),
    "codex_condition": (2, "[YADRO-E2303]"),
    "codex_loop0": (2, "[YADRO-E2303]"),
    "substitution_sanitizer": (2, "[YADRO-E2101]"),
    "substitution_sanitizer's": (2, "[YADRO-E2101]"),
    "substitution_hash": (2, "[YADRO-E2101]"),
    "audit_pipe": (2, "[YADRO-E2301]"),
    "audit_source_inside": (2, "[YADRO-E2301]"),
    "audit_binary": (2, "[YADRO-E2301]"),
    "audit_nested_sink": (2, "[YADRO-E2301]"),
    "audit_mandate_deep": (2, "[YADRO-E2202]"),
    "audit_alias_original": (2, "[YADRO-E2301]"),
    "audit_loop_accumulation": (2, "[YADRO-E2301]"),
    "audit_sink_into_condition": (2, "[YADRO-E2301]"),
    "audit_sanitize_overwrite": (2, "[YADRO-E2301]"),
    "audit_double_pipe": (2, "[YADRO-E2301]"),
    "audit_parameter_into_sink": (2, "[YADRO-E2303]"),
    "without_point_entry": (3, "No entry point: program must declare function 'main'."),
    "main_with_parameter": (3, "Entry point 'main' must not accept parameters."),
    "duplicate_main": (3, "Function 'main' is declared more than once"),
    "call_unknown": (3, "Unknown function 'not_such'"),
    "arity_few": (3, "Function 'f' expects 2 argument(s), got 1"),
    "arity_many": (3, "Function 'f' expects 1 argument(s), got 3"),
    "lexer_unknown_character": (3, "Unknown character '@'"),
    "division_on_zero": (3, "Division by zero"),
    "overflow_i64": (3, "is outside i64"),
    "implicit_flow_leak": (2, "[YADRO-E2302]"),
    "implicit_flow_nested": (2, "[YADRO-E2302]"),
    "multi_label_pii": (2, "[YADRO-E2301]"),
    "multi_label_financial": (2, "[YADRO-E2301]"),
    "multi_label_health": (2, "[YADRO-E2301]"),
    "multi_label_credentials": (2, "[YADRO-E2301]"),
    "leak_chain": (2, "[YADRO-E2301]"),
    "location_leak": (2, "[YADRO-E2301]"),
    "db_write_leak": (2, "[YADRO-E2301]"),
    "log_pii_leak": (2, "[YADRO-E2301]"),
}


def main():
    files = {path.stem: path for path in (ROOT / "examples").glob("*.yad")}
    if files.keys() != CASES.keys():
        raise SystemExit(
            f"Example expectations differ: {sorted(files.keys() ^ CASES.keys())}"
        )
    for name, (status, marker) in CASES.items():
        args = (
            ["compile", str(files[name]), "--ir"]
            if status == 0
            else ["scan", str(files[name])]
        )
        result = subprocess.run(
            [sys.executable, "-m", "src.guard_cli", *args],
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=30,
            check=False,
        )
        stream = result.stderr if status else result.stdout
        if result.returncode != status or marker not in stream:
            raise SystemExit(
                f"{name}: expected exit {status} and {marker!r}, got {result.returncode}: {result.stderr}"
            )
        print(f"{name} exit {status}: matched {marker}")
    print(f"Verified {len(CASES)} examples.")


if __name__ == "__main__":
    main()
