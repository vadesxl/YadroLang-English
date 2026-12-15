"""Small in-memory checks of compiler and reader contracts."""

import io
import json
import unittest
from unittest.mock import patch

from src import guard_cli, mcp_guard_v2, proof_seal_verify
from src import main as compiler
from src.ethics import EthicalAnalyzer
from src.lexer import Lexer
from src.syntax import (
    Assign,
    Binary,
    Call,
    Ident,
    If,
    NumberLit,
    Parser,
    ParserError,
    Return,
    While,
)
from tests.proof_verify_fixtures import valid_bytes


class AnalysisInvariantTests(unittest.TestCase):
    def test_loop_condition_observes_the_back_edge(self):
        analyzer = EthicalAnalyzer()
        condition = Ident(name="flag")
        loop = While(
            condition=condition, body=[Assign(name="flag", value=Ident(name="sample"))]
        )
        observed = []

        def record(expression, env, pc):
            if expression is condition:
                observed.append(set(env["flag"]))

        with patch.object(analyzer, "_scan_expression", record):
            analyzer._scan_body([loop], {"flag": set(), "sample": {"PII"}}, set())
        self.assertIn({"PII"}, observed)

    def test_conditional_return_preserves_fallthrough_control(self):
        analyzer = EthicalAnalyzer()
        later = NumberLit(value=7)
        branch = If(
            condition=Ident(name="flag"), then_branch=[Return(value=NumberLit(value=1))]
        )
        observed = []

        def record(expression, env, pc):
            if expression is later:
                observed.append(set(pc))

        with patch.object(analyzer, "_scan_expression", record):
            analyzer._scan_body([branch, later], {"flag": {"PII"}}, set())
        self.assertEqual([{"PII"}], observed)

    def test_expression_summary_visits_nested_argument_effects(self):
        analyzer = EthicalAnalyzer()
        analyzer.pc_summary = {}
        analyzer.leak_summary = {"sample": {(0, "PII")}}
        nested = Call(name="sample", arguments=[Ident(name="value")])
        outer = Call(name="print", arguments=[nested])
        # The sample function has a constant return but a separate parameter effect.
        with patch.object(
            analyzer,
            "_labels",
            side_effect=lambda node, env: {"PII"} if isinstance(node, Ident) else set(),
        ):
            self.assertTrue(analyzer._expression_leaks(outer, {}, set()))

    def test_manifest_reader_requests_bounded_bytes(self):
        sizes = []

        class Reader(io.BytesIO):
            def read(self, size=-1):
                sizes.append(size)
                return super().read(size)

        with patch(
            "pathlib.Path.open", return_value=Reader(b'{"version":"1.0","tools":[]}')
        ):
            self.assertEqual([], mcp_guard_v2._load_json("sample.json")["tools"])
        self.assertEqual([mcp_guard_v2.MAX_BYTES + 1], sizes)

    def test_text_diagnostic_stays_on_one_line_for_one_finding(self):
        name = "sample" + chr(10) + "name"
        manifest = {
            "version": "1.0",
            "tools": [{"name": name, "labels": ["PII"], "capabilities": ["LogAccess"]}],
        }
        with patch(
            "pathlib.Path.open", return_value=io.BytesIO(json.dumps(manifest).encode())
        ):
            out, err = io.StringIO(), io.StringIO()
            status = mcp_guard_v2.run(["scan", "sample.json"], out, err)
        self.assertIn(status, (mcp_guard_v2.EXIT_POLICY, mcp_guard_v2.EXIT_SOURCE))
        self.assertEqual(1, len((out.getvalue() + err.getvalue()).splitlines()))

    def test_verifier_returns_a_structured_canonicalization_error(self):
        data = valid_bytes()
        # The input fits the reduced limit. Its canonical trailing newline takes one more byte.
        from src import proof_seal

        with patch.object(proof_seal, "MAX_SEAL_BYTES", len(data) - 1):
            result = proof_seal_verify.verify_bytes(data.rstrip(b"\n"))
        self.assertFalse(result.valid)
        self.assertEqual(
            proof_seal_verify.ProofCanonicalError.code, result.diagnostic_code
        )

    def test_parser_checks_both_block_and_tree_depth(self):
        cases = (
            ("fn main() { if true { if true { } } }", 2, "nesting limit"),
            ("fn main() { return 1 + 2 + 3 }", 3, "syntax tree nesting limit"),
        )
        for source, budget, diagnostic in cases:
            with self.subTest(diagnostic=diagnostic):
                self.assertTrue(Parser(Lexer(source).tokens()).parse().functions)
                with (
                    patch.object(Parser, "MAX_DEPTH", budget),
                    self.assertRaisesRegex(ParserError, diagnostic),
                ):
                    Parser(Lexer(source).tokens()).parse()

    def test_json_decoder_limits_are_input_errors(self):
        with (
            patch("pathlib.Path.read_text", return_value="{}"),
            patch("json.loads", side_effect=RecursionError("decoder nesting limit")),
        ):
            error = io.StringIO()
            self.assertEqual(
                guard_cli.EXIT_SOURCE,
                guard_cli.run(["policy", "check", "sample.json"], io.StringIO(), error),
            )
            self.assertIn("invalid policy JSON", error.getvalue())
        with (
            patch("pathlib.Path.open", return_value=io.BytesIO(b"{}")),
            patch("json.loads", side_effect=ValueError("decoder integer limit")),
        ):
            error = io.StringIO()
            self.assertEqual(
                mcp_guard_v2.EXIT_SOURCE,
                mcp_guard_v2.run(["scan", "sample.json"], io.StringIO(), error),
            )
            self.assertIn("invalid manifest JSON", error.getvalue())

    def test_constant_folding_uses_signed_target_width(self):
        add = Binary(
            op="+", left=NumberLit(value=compiler.I64_MAX), right=NumberLit(value=1)
        )
        self.assertEqual(compiler.I64_MIN, compiler._constant_int(add))

    def test_dynamic_division_has_an_explicit_ir_guard(self):
        ir = compiler.compile(
            "fn divide(x) { return 6 / x } fn main() { return divide(2) }"
        )
        self.assertIn("llvm.trap", ir)
        self.assertIn("sdiv", ir)

    def test_structural_verification_checks_entry_references(self):
        from tests.proof_verify_fixtures import encoded, parsed

        value = parsed()
        value["analysis"]["entry_points"] = []
        result = proof_seal_verify.inspect_bytes(encoded(value))
        self.assertEqual(
            proof_seal_verify.ProofReferenceError.code, result.diagnostic_code
        )
