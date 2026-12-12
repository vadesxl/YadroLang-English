# Yadro Proof Seal v1

This document describes the v1 design before the public schema freeze. The standalone model and byte verifier are implemented. Compiler and CLI integration are planned. [Implementation status](PROOF_SEAL_IMPLEMENTATION.md)

## Purpose and scope

The Yadro Proof Seal (`.yproof`) is a proposed deterministic compile-time artifact for a versioned policy contract. The intended producer binds policy analysis evidence to a verified LLVM module and the exact bytes of a native object, subject to the recorded assumptions.

The current core is unsigned and records `{"mode":"unsigned","authenticity":"not-provided"}`. Its self-digest detects inconsistency within the document. An authenticated envelope is planned.

## Planned compiler pipeline

```text
source -> parse -> semantics/types -> Ethical Checker -> immutable evidence
                                                       |
                                    LLVM CodeGen -> parse/verify
                                                       |
                                      native object -> exact digest
                                                       |
                                    canonical seal -> atomic write
```

The planned producer emits the seal only after policy analysis, LLVM verification and object emission succeed.

## Two-stage verifier dispatch

Verifier bounded preflight:

1. accepts an in-memory byte string of at most 1 MiB;
2. parses JSON with duplicate-key rejection and depth 16;
3. extracts only `schema`, `subject.policy_schema_version`, `subject.llvm_normalization_version` as bounded strings;
4. selects the exact validator/canonicalizer tuple;
5. an unsupported tuple yields a controlled version diagnostic;
6. then full strict validation runs with unknown-field rejection.

Preflight does not accept a proof as valid and does not hash it.

## Deterministic core

Schema: `yadro-proof-seal-1.0`.

Canonical bytes:

- UTF-8 without BOM, exactly one trailing LF;
- strings are NFC Unicode scalar sequences, surrogate code points forbidden;
- object keys sorted by Unicode code point;
- compact separators, non-ASCII emitted directly;
- integers only `0..9007199254740991`, floats forbidden;
- duplicate/unknown fields forbidden;
- semantic sets unique and sorted by canonical UTF-8 bytes;
- `call_sites` and `assumptions` sorted by `id`;
- no timestamps, hostnames, usernames, or absolute paths.

`seal_sha256` is excluded from the payload:

```text
SHA-256("YADRO-PROOF-SEAL\0" || "1.0\0" || canonical_payload_without_seal_sha256)
```

Received document bytes must match the canonical encoding. Self-digest is not authentication.

## Bounds

The verifier checks the byte length and JSON depth before parsing. The schema limits the seal to 1 MiB, JSON depth to 16, call sites to 10,000, entry points to 256, and assumptions to 2,000. Most semantic sets accept 32 values. Identifiers and diagnostic module paths accept at most 256 and 512 UTF-8 bytes respectively.

## Subject binding

The subject records `policy_schema_version = yadro-policy-1.0`, `llvm_normalization_version = yadro-llvm-normalization-1.0`, SHA-256 digest claims for source, policy, normalized LLVM and artifact bytes, the target triple and the artifact kind. The verifier uses the serialized versions.

The byte verifier validates the shape of the subject's digests. Independent comparison against the source, policy, LLVM and artifact bytes is planned.

## Stable evidence identities

Module ID:

```text
SHA-256("YADRO-MODULE\0" || frontend || "\0" || exact_source_bytes)
```

A serialized call site contains `id`, `module_id`, `semantic_kind`, `caller`, `callee`, `span`, semantic evidence sets, and `status`. `compiler.frontend` is taken from the top-level compiler identity and is not duplicated. The V1 semantic-kind vocabulary contains one stable non-localized value: `call`.

Call-site ID:

```text
SHA-256("YADRO-CALL-SITE\0" || frontend || "\0" || module_id || "\0" || caller || "\0" || callee || "\0" || semantic_kind || "\0" || start_byte || "\0" || end_byte || "\0" || ordinal)
```

This formula matches the shared Phase 1 implementation: the domain separator already contains a terminal NUL, then identity fields are joined with a single NUL. `module_id` is lowercase SHA-256. `semantic_kind` must be `call`. The verifier reconstructs the inputs and compares the serialized/computed ID via constant-time comparison.

Assumption ID:

```text
SHA-256("YADRO-ASSUMPTION\0" || canonical_assumption_without_id)
```

The old pre-freeze draft without `module_id`/`semantic_kind` was unverifiable and is intentionally not supported. This is a schema correction before the public v1 freeze.

Span invariants: `start_byte <= end_byte`, offsets and ordinal are in the safe-integer range. Mapping a span to a source node remains a compiler attestation while a source-free verifier has no source bytes.

A diagnostic module path is not an identity, uses `/`, is relative, and forbids empty, `.`/`..`, controls, drive, and UNC segments.

## Evidence model

The library defines immutable records for call sites. Each record contains content-bound identity and span, caller and callee, reachable entries, required and declared capabilities, incoming and outgoing labels, sanitizers and declassification, policy rules, implicit labels, assumptions and `allowed` status. Populating those records from the compiler is planned.

An external assumption stores content ID, ABI symbol/signature, capability, taint transform, trusted-sanitizer flag, ownership/lifetime, no-retain, and optional implementation digest. The compiler proves properties only relative to these assumptions.

## Evidence coverage

The verifier recomputes the identities of the recorded call sites. Establishing coverage of all relevant calls requires compiler integration and coverage invariants.

## Offline verifier

The library uses only the supplied seal bytes. `inspect_bytes` checks the schema, bounds, Unicode constraints, ordering, paths, content IDs and references. `verify_bytes` adds checks of the self-digest and exact canonical bytes. Both return structured results. Controlled failures use `YADRO-P1xxx` diagnostics.

The planned artifact verifier will also read external inputs and check their digests and bounded ELF, Mach-O or COFF headers against the recorded target. CLI integration remains planned.

## Required tests

- byte-identical canonical output and golden domain vectors;
- every array rejects unsorted/duplicate values;
- version preflight before strict schema;
- NFC, surrogates, duplicate/unknown fields, truncation, size/depth, and non-canonical bytes fail in a controlled way;
- forged call-site ID with recomputed outer seal fails;
- mutation of frontend/module/caller/callee/semantic_kind/span/ordinal is detected;
- identity domain separation for module/call-site/assumption;
- path and reference changes fail;
- artifact, policy and target swaps fail once artifact verification is implemented;
- Linux/macOS/Windows, no skips, hard failures, and finite timeouts.

## Phases

1. Immutable evidence and canonical serializer.
2. Bounded preflight, strict verifier, and unsigned result.
3. LLVM/object binding and atomic output.
4. Ethical Checker/MCP export and completeness invariants.
5. Standard authenticated envelope and English parity.

The current implementation covers phases 1 and 2. [Implementation status](PROOF_SEAL_IMPLEMENTATION.md)

