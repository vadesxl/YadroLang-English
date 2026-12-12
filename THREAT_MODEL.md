# Yadro Guard threat model

## Inputs and trust boundaries

Untrusted inputs include YadroLang source and Yadro MCP manifests. Source can contain recursive calls, expressions, branches and loops that carry sensitive data. A manifest can contain malformed fields, unknown tools and cyclic edges.

The operator chooses the effective policy and checks whether the declared capabilities, data labels and sanitizers reflect the deployment. The compiler, LLVM, native toolchain and linked implementations are trusted application components. The MCP scanner relies on the supplied graph and declarations.

## Checks

- Capability mandates constrain modeled calls from source functions, including transitive calls through helpers.
- The source analyzer tracks declared sensitivity labels through data and control dependencies. It checks source-level output and sensitive numeric results printed by the native entry wrapper. Branch and loop labels feed bounded, jointly converging interprocedural summaries. [Flow and return checks](docs/analysis/reviewed-flow-fixes.md)
- Source validation covers reserved policy symbols, inferred types and selected arithmetic errors such as literal range and constant zero divisors.
- The MCP scanner validates the Yadro schema and tracks labels to a bounded fixpoint. It reports flows into privileged tools and the configured excessive-capability threshold. [MCP manifest schema](MCP_SCHEMA.md)
- LLVM verification checks the generated module. Native smoke tests exercise the documented ABI with test implementations. [Native ABI](ABI.md)

## Scope limits

Runtime compromise, malicious toolchains, microarchitectural side channels and arbitrary vendor MCP formats are outside scope. Dynamic `i64` overflow is not comprehensively trapped. External implementations and sanitizer behavior require independent assurance. MCP results apply to declared flow edges and capabilities. Audit records capture modeled decisions, and unsigned Proof Seal verification covers structural consistency. [Proof Seal status](PROOF_SEAL_IMPLEMENTATION.md)

The parser limits syntactic nesting and AST depth. The flow analyzer bounds fixpoint rounds and counts statement visits. The MCP scanner reads at most the configured byte limit plus one sentinel byte before parsing. These limits apply at the corresponding stage. The caller remains responsible for filesystem access and process isolation. Integer addition, subtraction and multiplication follow signed 64-bit wraparound in constant folding. Generated signed division guards zero divisors and the minimum signed value divided by minus one.
