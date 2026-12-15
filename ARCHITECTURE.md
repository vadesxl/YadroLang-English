# Architecture

```text
.yad source -> lexer -> parser -> semantic checks -> type inference
            -> policy analysis -> LLVM generation and verification -> native object
```

The `src.guard_cli` module implements source scan, compile, audit, policy and version commands. It delegates MCP graph scanning to `src.mcp_guard_v2`, which validates the versioned Yadro manifest and propagates labels across declared edges. Source scan and compile use the compiler pipeline. Audit uses the same semantic and type checks before policy analysis and returns the analyzer's records. [CLI reference](CLI.md) · [MCP schema](MCP_SCHEMA.md)

The source analyzer uses a finite sensitivity lattice, label-preserving return and parameter summaries, control-flow labels and bounded fixpoints. A command can load an effective policy for its invocation. [Policy specification](POLICY_SPEC.md)

LLVM code generation stores user `bool` values as `i1` and retains `i1` in user-function signatures and returns. The numeric printing path extends `i1` to `i64` for `printf`. External policy functions use `i64` arguments and returns. ABI symbols are mangled deterministically. [Native ABI](ABI.md)

The three public ethics modules expose the same analyzer. Return summaries, parameter-effect summaries and diagnostics share a control-flow traversal. Only reachable branch exits contribute to the next statement. Loop predicates are checked at entry and at the back edge. The `src.typecheck` compatibility API delegates to the compiler's type checker.
