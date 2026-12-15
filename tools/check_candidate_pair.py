"""Compare two immutable Git snapshots without checking out or executing either tree."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYSTEMS = ("ubuntu-latest", "windows-latest", "macos-latest")


def blob(repository, commit, path):
    return subprocess.run(
        ["git", "-C", str(repository), "cat-file", "blob", f"{commit}:{path}"],
        check=True,
        stdout=subprocess.PIPE,
        timeout=30,
    ).stdout


def check_states(snapshot, repository, commit, required):
    """Select the latest GitHub Actions check for each name at the exact revision."""
    pages = snapshot if isinstance(snapshot, list) else [snapshot]
    runs = {item["id"]: item for page in pages for item in page["check_runs"]}
    if not pages or any(page["total_count"] != len(runs) for page in pages):
        raise ValueError("incomplete or inconsistent check-run export")
    states = {}
    for name in required:
        named = [
            item
            for item in runs.values()
            if item["name"] == name
            and item["app"]["slug"] == "github-actions"
            and item["url"]
            == f"https://api.github.com/repos/{repository}/check-runs/{item['id']}"
        ]
        current = [item for item in named if item["head_sha"] == commit]
        if not current:
            states[name] = "stale" if named else "missing"
            continue
        latest = max(current, key=lambda item: item["id"])
        if latest["status"] != "completed":
            states[name] = "pending"
        elif latest["conclusion"] == "success":
            states[name] = "success"
        else:
            states[name] = "failed"
    return states


def main():
    import check_parity

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counterpart", type=Path)
    parser.add_argument("english_sha")
    parser.add_argument("counterpart_sha")
    parser.add_argument(
        "--check-runs",
        nargs=2,
        type=Path,
        metavar=("ENGLISH_JSON", "COUNTERPART_JSON"),
        help="also verify GitHub check-run snapshots for both commits",
    )
    args = parser.parse_args()
    if not all(
        re.fullmatch("[0-9a-f]{40}", sha)
        for sha in (args.english_sha, args.counterpart_sha)
    ):
        parser.error("both refs must be full commit SHAs")
    left = blob(ROOT, args.english_sha, "tools/check_parity.py")
    right = blob(args.counterpart, args.counterpart_sha, "tools/check_parity.py")
    if left != right or left.replace(b"\r\n", b"\n") != Path(
        check_parity.__file__
    ).read_bytes().replace(b"\r\n", b"\n"):
        raise SystemExit(
            "Candidate validator identity differs from its counterpart or the executing validator."
        )
    with tempfile.TemporaryDirectory() as directory:
        english, localized = (
            Path(directory) / name for name in ("english.json", "counterpart.json")
        )
        english.write_bytes(blob(ROOT, args.english_sha, "spec/semantic_surface.json"))
        localized.write_bytes(
            blob(args.counterpart, args.counterpart_sha, "spec/semantic_surface.json")
        )
        check_parity.main(english, localized)
    print(
        f"{args.english_sha} <-> {args.counterpart_sha}; validator sha256 {hashlib.sha256(left).hexdigest()}"
    )
    if args.check_runs:
        shared = ["snapshot-parity", *(f"native ({system})" for system in SYSTEMS)]
        english = [
            *shared,
            *(f"test ({system}, 3.11)" for system in SYSTEMS),
            *(f"test (ubuntu-latest, {v})" for v in ("3.12", "3.13", "3.14")),
        ]
        russian = [*shared, *(f"test ({system})" for system in SYSTEMS)]
        complete = True
        for path, repo, sha, required in (
            (
                args.check_runs[0],
                "vadesxl/YadroLang-English",
                args.english_sha,
                english,
            ),
            (args.check_runs[1], "vadesxl/YadroLang", args.counterpart_sha, russian),
        ):
            try:
                states = check_states(
                    json.loads(path.read_text(encoding="utf-8-sig")),
                    repo,
                    sha,
                    required,
                )
            except (OSError, ValueError, KeyError, TypeError) as error:
                parser.exit(2, f"Invalid check-run snapshot for {repo}: {error}\n")
            print(f"{repo} {sha}")
            for name, state in states.items():
                print(f"  {name}: {state}")
            complete = complete and all(state == "success" for state in states.values())
        if not complete:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
