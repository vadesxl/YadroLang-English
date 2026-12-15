# Yadro Guard CLI

From the repository root with the runtime dependencies installed, use `python -m src.guard_cli`. Installing the project also provides the equivalent `yadro-guard` console command. [Installation](README.md#quickstart)

```bash
yadro-guard --version
python -m src.guard_cli version
python -m src.guard_cli version --verbose
yadro-guard scan examples/test.yad
python -m src.guard_cli scan examples/leak.yad --format json
python -m src.guard_cli scan examples/leak.yad --format sarif
yadro-guard audit examples/safe.yad
yadro-guard compile examples/test.yad --ir
python -m src.guard_cli compile examples/test.yad -o kernel.o
yadro-guard policy check policies/example.json
python -m src.guard_cli scan examples/test.yad --policy policies/example.json --format sarif
yadro-guard mcp scan tests/fixtures/mcp-clean.json --format json
yadro-guard-mcp scan tests/fixtures/mcp-clean.json
```

Both leak scans exit with code `2`. The JSON diagnostic has `code` equal to `YADRO-E2301` and the SARIF entry has `ruleId` equal to `YADRO-E2301`. Source diagnostics go to stderr. MCP findings go to stdout and invalid MCP manifest errors go to stderr. [Diagnostics](DIAGNOSTICS.md)

`compile --ir` prints verified IR. Without `--ir`, the compiler emits an object at the path set by `-o` or at `kernel.o` by default. Windows native output requires a compatible clang toolchain. [Native ABI](ABI.md)

`audit` checks source policy and emits audit records. Use `--format json` for structured records. A source scan or audit can load a version `1.0` JSON policy for one invocation. [Policy specification](POLICY_SPEC.md)

The verbose version output identifies the Python, LLVM and llvmlite versions, target triple and clang location. Wheels built by the release workflow also carry the verified source commit. Local builds without a revision stamp report that explicitly.

## Exit codes

| Code | Command result |
| --- | --- |
| `0` | Success |
| `2` | Policy violation or command-line usage error |
| `3` | Invalid input, source error, filesystem error or invalid policy |
| `4` | Internal compiler or scanner failure |
