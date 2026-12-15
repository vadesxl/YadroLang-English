# Yadro Proof Seal implementation status

## Implemented in this checkout

- The `src.proof_seal` library defines immutable evidence records, source and call-site identities, content-addressed assumptions, canonical UTF-8 JSON serialization and the seal self-digest.
- The `src.proof_seal_verify` library checks the byte, depth and version limits, rejects duplicate object keys and then validates structure, ordering, identifiers and references.
- `inspect_bytes` checks structure and references. `verify_bytes` also checks the seal self-digest and exact canonical bytes. Both return a structured result with unsigned trust state on success and a `YADRO-P1xxx` diagnostic on controlled validation failure.
- Test fixtures cover deterministic serialization, identity vectors, invalid structures and byte mutations. The benchmark includes a non-empty seal with 32 call sites and eight assumptions.

## Integration work

The compiler already has policy audit records, verified LLVM IR and native object emission. The current records do not populate the proof model. The verifier accepts only seal bytes and does not take source, policy, LLVM or object bytes as inputs.

1. Capture parser byte spans, the effective policy and typed call-site evidence.
2. Normalize LLVM and bind the seal to source, effective policy, LLVM and exact artifact bytes.
3. Implement bounded native artifact inspection and atomic seal output.
4. Add CLI generation and verification, and exercise production and completeness invariants.
5. Define an authenticated envelope and coordinate parity.

The unsigned result can establish structural consistency of the recorded evidence. Authenticity, completeness and independent verification of source or artifact bindings remain outside the current library. [Proof Seal design](PROOF_SEAL.md)

The model and verifier use the same scalar limits. Reachable entry names must refer to entries declared in the evidence document. Canonical serialization failures return a structured verifier diagnostic. These checks establish internal consistency within the unsigned evidence.
