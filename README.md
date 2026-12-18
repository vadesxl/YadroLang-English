# YadroLang English

[![CI](https://github.com/vadesxl/YadroLang-English/actions/workflows/run.yml/badge.svg)](https://github.com/vadesxl/YadroLang-English/actions/workflows/run.yml)
[![Tests](https://github.com/vadesxl/YadroLang-English/actions/workflows/unit-tests.yml/badge.svg)](https://github.com/vadesxl/YadroLang-English/actions/workflows/unit-tests.yml)
[![Release](https://img.shields.io/github/v/release/vadesxl/YadroLang-English)](https://github.com/vadesxl/YadroLang-English/releases/latest)
[![License: GPL-3.0-only](https://img.shields.io/badge/License-GPL--3.0--only-blue.svg)](LICENSE)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/vadesxl/YadroLang-English/badge)](https://scorecard.dev/viewer/?uri=github.com/vadesxl/YadroLang-English)

YadroLang English (`yadro-guard`) is an open-source (`GPL-3.0-only`) compile-time policy compiler and static analyzer for `.yad` programs, paired with a deterministic static graph scanner for versioned Yadro MCP security manifests. It compiles `.yad` source files to verified LLVM IR (`llvmlite==0.49.0`) and native object files while checking capability mandates and sensitivity flows statically. [Changelog](CHANGELOG.md) · [Release history](https://github.com/vadesxl/YadroLang-English/releases)

## Example: compile-time and MCP graph interception

```mermaid
flowchart LR
  A[".yad source"] --> B["Lexer and Parser"]
  B --> C["Type and Return-Path Checker"]
  C --> D["Ethical Analyzer (Mandates, Taint, PC-Label)"]
  D -->|Leak or Missing Mandate| E["Blocked: exit 2 (YADRO-E2301 / E2302)"]
  D -->|Safe or Sanitized| F["Verified LLVM IR -> Native .o"]
```

Every output below comes directly from running `yadro-guard` on files in `examples/` and `tests/fixtures/` inside this repository.

1. **Direct PII leak blocked (`examples/leak.yad`):** `leak()` holds `[NetworkAccess]`, so capability checks alone pass, yet un-sanitized `user.data()` reaches `net.send`:

```text
fn leak() requires [NetworkAccess] {
    let profile = user.data()
    return net.send(profile)
}
```

```bash
yadro-guard scan examples/leak.yad
```

```text
examples/leak.yad:7: [YADRO-E2301] Data leak (line 7): PII data reaches sink 'net.send' without an allowed sanitizer.
# exit code: 2 (LLVM IR and object file are not emitted)
```

2. **Implicit control-flow leak blocked (`examples/implicit_flow_leak.yad`):** `net.send(1)` sends only a constant `1`, but executes under a PII branch condition (`if profile > 0`), caught via PC-label tracking:

```text
fn spy() requires [NetworkAccess] {
    let profile = user.data()
    if profile > 0 {
        net.send(1)
    }
    return 0
}
```

```bash
yadro-guard scan examples/implicit_flow_leak.yad
```

```text
examples/implicit_flow_leak.yad:8: [YADRO-E2302] Implicit information flow (line 8): sink 'net.send' is controlled by sensitive data (PII).
# exit code: 2
```

3. **Sanitized flow allowed with audit trail (`examples/safe.yad`):** passing the same data through `anonymize(profile)` clears the leak finding and records a `[SANITIZED]` trail:

```text
fn export() requires [NetworkAccess] {
    let profile = user.data()
    let clean = anonymize(profile)
    return net.send(clean)
}
```

```bash
yadro-guard audit examples/safe.yad
```

```text
============================================================
YADROLANG ETHICAL ANALYZER v2.1 - AUDIT REPORT
============================================================
[SANITIZED] PII: anonymize ->  -> declassified (line 7)
Findings: 1
# exit code: 0
```

4. **Static MCP tool-graph leak blocked (`tests/fixtures/mcp-leak.json`):** propagating `PII` from `read_profile` across a declared flow edge into `http_post` (`NetworkAccess`):

```json
{
  "version": "1.0",
  "tools": [
    {"name": "read_profile", "labels": ["PII"]},
    {"name": "http_post", "capabilities": ["NetworkAccess"]}
  ],
  "flows": [
    ["read_profile", "http_post"]
  ]
}
```

```bash
yadro-guard mcp scan tests/fixtures/mcp-leak.json
```

```text
YADRO-MCP-2301: Sensitive data reaches privileged MCP tool 'http_post'
# exit code: 2
```

## What is implemented now

- **Language and LLVM compiler (`src/lexer.py`, `src/syntax.py`, `src/typesys.py`, `src/typesound.py`, `src/codegen.py`, `src/codegen_verified.py`, `src/abi.py`):** Functions, local variables, assignment, recursion, `if/else`, `while`, inferred `i64` and `bool` types, restricted string printing, return-path enforcement on all helper paths, LLVM IR verification on compile, and native `.o` object emission. [Type system](TYPE_SYSTEM.md) · [Native ABI](ABI.md)
- **Static policy and ethical analyzer (`src/ethics_v21.py`, `src/ethics_flow.py`):** Capability mandates declared with `requires [...]`, multi-label sensitivity propagation (`PII`, `Financial`, `Health`, `Credentials`, `Location`), interprocedural summaries, control-flow (PC-label) dependency tracking, label-specific declassification with `SANITIZED` audit records, and immutable custom JSON policies. The native entry wrapper's printed result is subject to policy checks. [Architecture](ARCHITECTURE.md) · [Flow and return checks](docs/analysis/reviewed-flow-fixes.md) · [Policy specification](POLICY_SPEC.md)
- **CLI (`src/guard_cli.py`, `src/mcp_guard_v2.py`):** `yadro-guard` and `yadro-guard-mcp` entry points supporting `scan`, `compile`, `audit`, `policy check`, `mcp scan`, and `version` commands with text, JSON, and SARIF 2.1.0 outputs and deterministic exit codes (`0`, `2`, `3`, `4`). [CLI reference](CLI.md) · [Diagnostics](DIAGNOSTICS.md)
- **Static MCP tool-graph scanner (`src/mcp_guard_v2.py`):** Bounded label fixpoint over declared graph edges in Yadro's versioned JSON manifest schema, reporting sensitive flows into privileged capabilities and tools reaching the configured capability threshold. [MCP manifest schema](MCP_SCHEMA.md)
- **Standalone Proof Seal library (`src/proof_seal.py`, `src/proof_seal_verify.py`):** Typed evidence model, canonical serialization, and offline structural byte verifier for unsigned evidence payloads. [Proof Seal specification](PROOF_SEAL.md) · [Implementation status](PROOF_SEAL_IMPLEMENTATION.md)
- **Bilingual semantic parity:** Shared declared semantic surface verified against the pinned Russian frontend repository (`vadesxl/YadroLang`). [Semantic parity](SEMANTIC_PARITY.md)

## Explicitly not implemented and out of scope

- **Proof Seal is currently an unsigned library only:** The compiler and CLI do not emit Proof Seals yet, and the verifier performs unsigned structural checks only; it does not establish cryptographic provenance, signatures, or evidence coverage. [Implementation status](PROOF_SEAL_IMPLEMENTATION.md)
- **No runtime enforcement agent or desktop plugin:** This repository contains no runtime proxy, daemon, secret vault, host firewall, or IDE plugin; all code in this repository is released under `GPL-3.0-only`.
- **Scoped MCP input format:** The MCP scanner evaluates Yadro's versioned tool-graph manifest schema (`MCP_SCHEMA.md`), not arbitrary third-party `mcp.json` client configurations or live MCP transport traffic.
- **Static boundary assumptions:** The analyzer trusts policy declarations and external implementations for declared effects and declassification. Runtime authorization, external ABI libraries, malicious toolchains, dynamic `i64` overflow coverage, a general string/memory ownership model, and microarchitectural side channels are outside the stated checks. [Threat model](THREAT_MODEL.md) · [Feature status](FEATURE_STATUS.md)

## Quickstart

Use Python 3.11 or newer on a platform with an `llvmlite 0.49.0` wheel. CI runs the regression suite on Linux x86-64 with Python 3.11 through 3.14 and on Windows x86-64 and macOS arm64 with Python 3.11. From the repository root in an active Python environment, install the locked wheels and the checkout.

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
yadro-guard mcp scan tests/fixtures/mcp-leak.json --format json
```

The leak fixture exits with code `2` and emits `YADRO-E2301` on stderr. `tests/fixtures/mcp-leak.json` exits with code `2` and emits `YADRO-MCP-2301` on stdout. The safe fixture exercises the analyzer's declared sanitizer model. [Policy specification](POLICY_SPEC.md) · [Diagnostics](DIAGNOSTICS.md)

The MCP scanner computes a bounded label fixpoint over declared graph edges and reports flows into privileged tools and tools that reach the configured capability threshold. The installed package also provides the `yadro-guard-mcp` console entry point. [MCP manifest schema](MCP_SCHEMA.md)

## Verification and CI

- **Locked builds across platforms:** Runtime, test, and build dependencies are pinned to SHA-256 wheel hashes (`--only-binary=:all: --require-hashes`) and exercised across Linux x86-64 (Python 3.11-3.14), Windows x86-64 (Python 3.11), and macOS arm64 (Python 3.11).
- **Automated workflows:** Regression suite (`unit-tests.yml`), 51 compiler/policy examples (`run.yml`), native ABI linking smoke checks (`native-abi.yml`), out-of-tree wheel smoke tests via `tools/check_wheel.py` (`package-smoke.yml`), semantic contract parity (`semantic-parity.yml`), benchmarks (`benchmarks.yml`), GitHub CodeQL, and OpenSSF Scorecard (`scorecard.yml`). [Contributing](CONTRIBUTING.md) · [Benchmarks](BENCHMARKS.md)
- **Project status and roadmap:** [Feature status](FEATURE_STATUS.md) · [Engineering roadmap](ROADMAP.md) · [Threat model](THREAT_MODEL.md) · [Security policy](SECURITY.md)

## Development

The English and Russian frontends share a declared semantic surface. The parity workflow compares it against a pinned counterpart snapshot and checks validator identity. [Semantic parity](SEMANTIC_PARITY.md)

Use the locked environment for the regression suite, native tests, benchmarks, and package checks. [Contributing](CONTRIBUTING.md)

For a suspected vulnerability, use the reporting instructions. [Security policy](SECURITY.md)

## License

YadroLang English is licensed under GPL-3.0-only. [License text](LICENSE)
