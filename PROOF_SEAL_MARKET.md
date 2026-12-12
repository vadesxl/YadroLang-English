# Yadro Proof Seal and other evidence mechanisms

This engineering note compares the control points for static analysis, runtime authorization and software provenance. Each addresses a different property of an agent deployment.

| Mechanism | Evidence |
| --- | --- |
| Source and manifest analysis | Reports modeled flow and capability violations before execution |
| Runtime authorization | Uses the current identity, context and policy to control an attempted action |
| Provenance attestations | Bind signed claims about origin or build process to artifacts |
| Proof-carrying authorization | Checks a proof against a stated policy and proof system before authorizing an action |
| Yadro Proof Seal library | Checks the structure, identities and self-digest of an unsigned evidence document |

The Proof Seal design proposes a future binding between compiler evidence and exact native object bytes. The current library verifies the evidence document only. Authenticity requires a trusted delivery channel or an authenticated envelope, and evidence coverage requires compiler integration. [Design](PROOF_SEAL.md) · [Implementation status](PROOF_SEAL_IMPLEMENTATION.md)
