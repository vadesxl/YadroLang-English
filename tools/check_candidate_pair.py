"""Compare two immutable Git snapshots without checking out or executing either tree."""

import argparse
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

import check_parity

ROOT = Path(__file__).resolve().parents[1]


def blob(repository, commit, path):
    return subprocess.run(
        ["git", "-C", str(repository), "cat-file", "blob", f"{commit}:{path}"],
        check=True,
        stdout=subprocess.PIPE,
        timeout=30,
    ).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counterpart", type=Path)
    parser.add_argument("english_sha")
    parser.add_argument("counterpart_sha")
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


if __name__ == "__main__":
    main()
