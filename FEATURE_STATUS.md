# Feature status

| Area | Current support |
| --- | --- |
| Language and compiler | Functions, typed locals, recursion, branches, loops, restricted string printing, LLVM verification and native object emission |
| Source policy | Capability mandates, explicit and control-flow sensitivity analysis, label-specific declassification and custom JSON policies |
| CLI | Source scan, compile, audit and policy validation. Text, JSON and SARIF scan output. Installed console entry points |
| MCP analysis | Versioned Yadro graph schema, bounded sensitivity propagation and a configurable excessive-capability heuristic |
| Proof Seal | Typed evidence model, canonical serialization and unsigned byte verification as library functions |
| CI | Compiler examples, regression tests, native smoke, locked package builds, benchmarks and semantic contract checks |

The language and policy analysis remain experimental. Future work includes an external runtime ABI library, integrated Proof Seal generation, authenticated evidence and a richer string and memory model. [Engineering roadmap](ROADMAP.md) · [Threat model](THREAT_MODEL.md)
