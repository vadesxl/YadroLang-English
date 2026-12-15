# Semantic surface parity

`spec/semantic_surface.json` is a machine-readable contract for the public semantic surface shared by the Russian and English prototypes. It covers normalized keyword roles, AST categories, types, built-in roles, capabilities, diagnostic families, CLI commands, and exit codes. Localized spellings are intentionally excluded from equality.

This check does **not** prove full compiler equivalence, identical LLVM IR, identical diagnostics, or behavioral equivalence for every program. Paired fixtures and compiler tests remain required.

## Two separate signals

`snapshot-parity` runs on every pull request and on pushes to `main`. It compares the current checkout with one reviewed, immutable counterpart commit and verifies that both copies of `check_parity.py` are byte-identical. A passing check records that these two snapshots have the same declared surface.

`pin-freshness` reads only counterpart Git reference metadata with `git ls-remote`; it never checks out or executes moving-branch code. A stale pin emits a visible warning so pin rot cannot stay silent, while the security-sensitive parity result remains reproducible.

Both checkout steps use `persist-credentials: false`; workflow permissions are `contents: read`; Python 3.11 is explicitly provisioned.

## Local snapshot check

From the English repository root, check out the counterpart commit listed as `COUNTERPART_PIN` in the workflow. Use the same Git line-ending conversion for both checkouts so the identity check reads comparable bytes.

```bash
git clone --no-checkout https://github.com/vadesxl/YadroLang.git ../YadroLang-parity
git -C ../YadroLang-parity checkout --detach 618380186c4a65cdf5b762c983947a7f75f9be5c
python tools/check_validator_identity.py tools/check_parity.py ../YadroLang-parity/tools/check_parity.py
python tools/check_parity.py spec/semantic_surface.json ../YadroLang-parity/spec/semantic_surface.json
python -m unittest tests.test_semantic_parity tests.test_semantic_workflow -v
```

## Coordinated update runbook

1. Prepare matching contract and validator changes in both repositories and test the candidate pair locally.
2. Merge each reviewed contract PR only after its ordinary platform CI passes.
3. Open reciprocal pin-update PRs using the resulting immutable merge SHAs.
4. Require `snapshot-parity` and the normal Linux, macOS, and Windows checks on both pin PRs.
5. Merge the reciprocal pins and run each workflow manually once. A later counterpart-only commit may make freshness warn again without invalidating the reviewed snapshot pair.

Never replace the immutable counterpart ref with a moving branch in `snapshot-parity`.

For two candidate commits, run `python tools/check_candidate_pair.py PATH_TO_COUNTERPART ENGLISH_SHA COUNTERPART_SHA` with full commit hashes available in the two local repositories. The command reads both immutable Git blobs, checks the validators against the executing copy, compares the manifests and prints both commit IDs. Include the output in the paired PRs before updating either pin.

To include hosted results, export the check runs for the exact commits and pass both files to the same command. The snapshots include Actions results for parity, native ABI and the regression matrix on both repositories.

```bash
gh api --paginate --slurp "repos/vadesxl/YadroLang-English/commits/$ENGLISH_SHA/check-runs?per_page=100" > english-checks.json
gh api --paginate --slurp "repos/vadesxl/YadroLang/commits/$COUNTERPART_SHA/check-runs?per_page=100" > counterpart-checks.json
python tools/check_candidate_pair.py ../YadroLang-parity "$ENGLISH_SHA" "$COUNTERPART_SHA" --check-runs english-checks.json counterpart-checks.json
```

The report lists the latest run of each required job at the selected SHA. Failed, pending, missing and stale results keep the exit status nonzero. The exports are local review evidence and can be discarded after use.
