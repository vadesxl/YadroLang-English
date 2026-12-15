# Benchmarks

The historical baseline was recorded on GitHub-hosted Ubuntu with Python 3.11.15 and llvmlite 0.43.0.

| Path | Median | p95 | Rounds |
| --- | ---: | ---: | ---: |
| Compile to verified LLVM IR | 1.4378 ms | 2.3291 ms | 40 |
| Ethical Analyzer | 0.1742 ms | 0.2106 ms | 80 |
| MCP graph scan | 0.4222 ms | 0.5283 ms | 120 |

Run `python -m benchmarks.run` with the current locked dependencies to measure the checkout on your machine. The JSON report includes the Python version, platform, sample counts and timings. [Historical baseline](benchmarks/baseline.json) · [Local setup](CONTRIBUTING.md#local-checks)

Save a reference run with `python -m benchmarks.run --output baseline-local.json`. Compare a later run with `python -m benchmarks.run --baseline baseline-local.json`. The report includes percentage changes in median and p95 when platform, Python, workload and sample counts match. The historical v1 MCP scanner measurements predate the current workload.
