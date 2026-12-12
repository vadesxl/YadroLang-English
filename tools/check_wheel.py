"""Install a local wheel in a temporary environment and exercise the installed commands."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "distribution",
        type=Path,
        help="one wheel or a directory containing exactly one wheel",
    )
    parser.add_argument(
        "--expected-commit", help="verify the source stamp of a release artifact"
    )
    args = parser.parse_args()
    wheels = (
        list(args.distribution.glob("*.whl"))
        if args.distribution.is_dir()
        else [args.distribution]
    )
    if len(wheels) != 1 or not wheels[0].is_file() or wheels[0].suffix != ".whl":
        parser.error("expected one wheel file")
    wheel = wheels[0].resolve()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        env = root / "venv"
        bin_dir = env / ("Scripts" if os.name == "nt" else "bin")
        suffix = ".exe" if os.name == "nt" else ""
        python, guard, mcp = (
            bin_dir / (name + suffix)
            for name in ("python", "yadro-guard", "yadro-guard-mcp")
        )

        def run(command):
            return subprocess.run(
                command,
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
                timeout=180,
            ).stdout.strip()

        run([sys.executable, "-m", "venv", env])
        run(
            [
                python,
                "-m",
                "pip",
                "install",
                "--only-binary=:all:",
                "--require-hashes",
                "-r",
                ROOT / "requirements.txt",
            ]
        )
        run([python, "-m", "pip", "install", "--no-index", "--no-deps", wheel])
        run([python, "-m", "pip", "check"])
        version = run(
            [
                python,
                "-c",
                'from importlib.metadata import version; print(version("yadro-guard"))',
            ]
        )
        if run([guard, "--version"]) != version or run([guard, "version"]) != version:
            raise SystemExit("installed CLI and package versions differ")
        if (
            args.expected_commit
            and f"Source revision {args.expected_commit}"
            not in run([guard, "version", "--verbose"]).splitlines()
        ):
            raise SystemExit(
                "installed source revision differs from the release commit"
            )
        manifest = ROOT / "tests" / "fixtures" / "mcp-clean.json"
        scan = json.loads(run([guard, "mcp", "scan", manifest, "--format", "json"]))
        if (
            scan["findings"]
            or scan["summary"]["tools"] != 0
            or run([mcp, "scan", manifest]) != "MCP tool graph is policy-clean"
        ):
            raise SystemExit("installed MCP entry points disagree on the clean fixture")
    print(f"Verified installed {wheel.name} outside the checkout.")


if __name__ == "__main__":
    main()
