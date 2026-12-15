# Technical audit scope

The checked-in suite covers capability mandates, multi-label flow and declassification, return paths, type inference and verified LLVM IR. Source CLI checks use reason-specific diagnostics. Native ABI checks link C test fixtures and exercise the resulting programs. Package smoke runs the installed console entry points outside the checkout.

The MCP scanner checks the declared Yadro v1.0 graph and the configured capability threshold. Its tests cover malformed fields, cyclic graphs, policy overrides and deterministic diagnostics. [MCP schema](MCP_SCHEMA.md)

Benchmark results describe the recorded environment and sample sizes. [Benchmarks](BENCHMARKS.md)

The threat model defines the analyzed source and manifest behaviors and the assumptions on external code, runtime and the toolchain. Report results with the source commit, platform and dependency versions so the checks can be reproduced. [Threat model](THREAT_MODEL.md) · [Contributing](CONTRIBUTING.md)
