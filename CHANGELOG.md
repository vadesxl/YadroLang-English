# Changelog

## [2.2.0] - 2026-12-15

- Scoped the repository to the open-source YadroLang compiler, source CLI (`yadro-guard`), static MCP manifest scanner (`yadro-guard-mcp`), and standalone Proof Seal libraries under `GPL-3.0-only`.
- Hardened interprocedural sensitivity and return-path analysis, immutable `Policy` configuration, bounded MCP manifest parsing, diagnostic sanitization, and Proof Seal validation.
- Locked runtime, test, and build dependencies to published wheels (`llvmlite==0.49.0`) with SHA-256 hashes; aligned Proof Seal default `llvm_compatibility` (`llvmlite-0.49`) and `yadro-guard-mcp` SARIF driver version with `src.version.VERSION`.
- Pinned GitHub Actions to 40-character commit SHAs, added the OpenSSF Scorecard workflow (`scorecard.yml`), enabled Private Vulnerability Reporting in `SECURITY.md`, and made release publication use verified tag workflow artifacts.

## [2.1.0] - 2026-07-10

### Ethical Analyzer v2.1
- Label-preserving interprocedural return and parameter summaries.
- Multi-label propagation, PC-label implicit-flow tracking, and bounded fixpoints.
- Label-specific declassification with SANITIZED audit records.
- Reserved source/sink/sanitizer spoof protection and stable diagnostic codes.
- Sound branch joins and zero-iteration loop-carried labels.

### Compiler and LLVM
- Inferred `i64`, `bool`, and restricted `string` semantics.
- Bool literals, mixed-type rejection, unreachable statement detection, and recursive inference fixpoint.
- LLVM ABI v1 symbol mangling, extern arity validation, typed boolean IR, terminator-safe blocks and verification on a successful compile.

### CLI and tooling
- Installable `yadro-guard` and `yadro-guard-mcp` console commands.
- Source scan/compile/audit/policy/version commands with isolated custom policies.
- Text, JSON, and SARIF 2.1.0 with stable exit codes.
- Yadro MCP tool-graph schema scanner for sensitive flows and excessive agency.
- Threat model, policy/MCP/ABI/diagnostic specs, feature matrix, bounded fuzz corpus, and measured benchmarks.

### Benchmarks
GitHub-hosted Ubuntu medians: compile to verified IR 1.4378 ms, Ethical Analyzer 0.1742 ms, MCP scan 0.4222 ms.

## [2.0.0] - 2026-07-10
Compiler hardening, reason-specific regression tests, cross-platform CI and a technical audit.
