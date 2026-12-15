# Contributing to YadroLang

For ordinary bugs, describe the expected and observed behavior and include the platform, Python version and checkout SHA. Use the security reporting instructions for suspected vulnerabilities. [Issues](https://github.com/vadesxl/YadroLang-English/issues) · [Security policy](SECURITY.md)

## Local checks

Use Python 3.11 or newer and stay at the repository root for these commands. The CI lock includes runtime, test and build wheels with SHA-256 hashes.

```bash
python -m pip install --only-binary=:all: --require-hashes -r requirements-ci.txt
python -m ruff check .
python -m ruff format --check src
python -m pytest -ra --cov=src --cov-report=term-missing
python tools/check_examples.py
python -m unittest tests.test_native_abi -v
python -m benchmarks.run
python -m build --no-isolation
python tools/check_wheel.py dist
```

Native tests require a C compiler and linker. Windows uses clang for object emission and the native smoke tests also use the LLD linker. [Native ABI](ABI.md)

The CLI workflow compiles accepted fixtures to verified IR, links a native example and checks rejection fixtures against the expected exit status and diagnostic. Add focused tests when changing compiler behavior and update the expectations in `tools/check_examples.py` if a checked fixture changes. [CLI workflow](.github/workflows/run.yml)

For package smoke, create a fresh virtual environment, install `requirements.txt` with `--only-binary=:all: --require-hashes`, and install the wheel from `dist/` with `--no-index --no-deps`. Run the installed commands from outside the checkout. [Package smoke workflow](.github/workflows/package-smoke.yml)

When changing the semantic surface, compare against the pinned counterpart contract and verify validator identity. [Semantic parity](SEMANTIC_PARITY.md)

## Release workflow

Pushing a new `v*` tag runs the release workflow. For manual dispatch with the GitHub CLI or API, use an existing tag that contains the workflow as the ref. The tag must match the package version in `pyproject.toml`. The compiler, regression, native ABI, parity, benchmark and package workflows must pass before publication. The release uses the package artifact from that same run and verifies the source commit and distribution hashes. [Release workflow](.github/workflows/release.yml)

## Issues, review and conduct

Use the issue tracker for questions and proposals. Before changing compiler behavior, record the affected entry points, an example of the expected result and how to verify it. Discuss changes to language semantics or ABI with a maintainer before implementing them. [Repository issues](https://github.com/vadesxl/YadroLang-English/issues)

In a pull request, link the issue, identify the tested commit and include the commands and results. A maintainer reviews the proposed behavior and the checks for the latest revision. After a change requested in review, push the correction to the PR branch and ask the reviewer to check the new revision.

Discuss the code respectfully. Harassment, discriminatory conduct and disclosure of personal information are unacceptable. Contact repository maintainers about conduct concerns. To request a private channel, use a generic message in the issue tracker and share details only after a maintainer establishes that channel. [Maintainer contact](SECURITY.md#reporting-a-vulnerability)

## License

Contributions are licensed under GPL-3.0-only. [License text](LICENSE)
