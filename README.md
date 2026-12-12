# YadroLang English

[![CI](https://github.com/vadesxl/YadroLang-English/actions/workflows/run.yml/badge.svg)](https://github.com/vadesxl/YadroLang-English/actions/workflows/run.yml)
[![Release](https://img.shields.io/github/v/release/vadesxl/YadroLang-English)](https://github.com/vadesxl/YadroLang-English/releases/latest)

YadroLang English compiles `.yad` programs to verified LLVM IR and native object files. Its static policy analyzer checks capability mandates and tracks declared sensitivity labels through expressions, function calls, branches and loops. Yadro Guard also scans the project's versioned MCP security manifests.

These instructions describe the current checkout. The published v2.1.0 release is an earlier source snapshot. [Release history](https://github.com/vadesxl/YadroLang-English/releases)

## Quickstart

Use Python 3.11 or newer on a platform with an llvmlite 0.49.0 wheel. CI runs the regression suite on Linux x86-64 with Python 3.11 through 3.14 and on Windows x86-64 and macOS arm64 with Python 3.11. From the repository root in an active Python environment, install the locked wheels and the checkout.

```bash
python -m pip install --only-binary=:all: --require-hashes -r requirements-ci.txt
python -m pip install --no-deps --no-build-isolation .
yadro-guard --version
yadro-guard compile examples/test.yad --ir
python -m src.guard_cli compile examples/test.yad -o kernel.o
```

The compile command emits an object file. Linking it requires a platform linker and implementations for any external policy functions the program calls. Windows native object emission requires a compatible `clang` executable in `PATH`. [Native ABI](ABI.md)

The module entry point also works directly from a checkout with the runtime wheels from `requirements.txt` installed. [CLI reference](CLI.md)

## Scan source and MCP manifests

```bash
yadro-guard scan examples/test.yad
python -m src.guard_cli scan examples/leak.yad --format json
yadro-guard audit examples/safe.yad --format json
yadro-guard policy check policies/example.json
yadro-guard mcp scan tests/fixtures/mcp-clean.json --format json
```

The leak fixture exits with code `2` and emits `YADRO-E2301` on stderr. The safe fixture exercises the analyzer's declared sanitizer model. [Policy specification](POLICY_SPEC.md) · [Diagnostics](DIAGNOSTICS.md)

The MCP scanner computes a bounded label fixpoint over declared graph edges and reports flows into privileged tools and tools that reach the configured capability threshold. The installed package also provides the `yadro-guard-mcp` console entry point. [MCP manifest schema](MCP_SCHEMA.md)

## Compiler and policy coverage

- The language supports functions, local variables, assignment, recursion, `if/else`, `while`, inferred `i64` and `bool` types, and direct string printing. [Type system](TYPE_SYSTEM.md)
- The compiler enforces capability mandates declared with `requires [...]`, propagates sensitivity labels across calls, and tracks control-flow dependencies. Helpers must return on every path. The native entry wrapper's printed result is subject to policy checks. [Architecture](ARCHITECTURE.md) · [Flow and return checks](docs/analysis/reviewed-flow-fixes.md)
- The analyzer relies on policy declarations and trusted implementations for external effects and declassification. Runtime authorization, arbitrary vendor MCP formats, malicious toolchains, dynamic `i64` overflow coverage and microarchitectural side channels are outside the stated checks. [Threat model](THREAT_MODEL.md) · [Feature status](FEATURE_STATUS.md)
- Proof Seal currently provides a standalone evidence model and an offline byte verifier for unsigned structural consistency. The compiler and CLI do not emit seals, and the verifier cannot establish provenance or evidence coverage. [Proof Seal specification](PROOF_SEAL.md) · [Implementation status](PROOF_SEAL_IMPLEMENTATION.md)

## Development

The English and Russian frontends share a declared semantic surface. The parity workflow compares it against a pinned counterpart snapshot and checks validator identity. [Semantic parity](SEMANTIC_PARITY.md)

Use the locked environment for the regression suite, native tests, benchmarks and package checks. [Contributing](CONTRIBUTING.md)

For a suspected vulnerability, use the reporting instructions. [Security policy](SECURITY.md)

## License

YadroLang English is licensed under GPL-3.0-only. [License text](LICENSE)
