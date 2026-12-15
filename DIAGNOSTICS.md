# Diagnostics

| Family | Meaning |
| --- | --- |
| `YADRO-SOURCE` | Source or input error without a specialized code |
| `YADRO-T2xxx` | Type and reachability errors in the compiler |
| `YADRO-E21xx` | Reserved policy symbols |
| `YADRO-E22xx` | Capability mandate violations |
| `YADRO-E23xx` | Explicit, interprocedural or control-flow violations |
| `YADRO-E29xx` | Bounded-analysis convergence failures or other policy errors |
| `YADRO-MCP-2301` | Sensitive labels reach a privileged MCP tool |
| `YADRO-MCP-2401` | An MCP tool meets or exceeds the capability threshold |
| `YADRO-P1xxx` | Proof Seal verifier library diagnostics |

Source diagnostics use stderr. MCP findings use stdout and MCP input errors use stderr. [CLI reference](CLI.md) · [Proof Seal status](PROOF_SEAL_IMPLEMENTATION.md)

`YADRO-E2903` reports exhaustion of the analysis statement-visit budget. Depth errors are source diagnostics. Unknown flags to the standalone compiler are command-line usage errors.
