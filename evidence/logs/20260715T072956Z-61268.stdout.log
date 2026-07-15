#!/usr/bin/env python3
"""Generate a sorted SHA-256 manifest for corpus artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys


def digest(path: pathlib.Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--roots", nargs="+", default=["datasets/README.md", "datasets/raw", "datasets/processed", "datasets/manifests", "datasets/statistics"])
    parser.add_argument("--output", default="evidence/hashes/corpus-sha256.json")
    args = parser.parse_args()
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    files = []
    for value in args.roots:
        root = pathlib.Path(value)
        if root.is_file():
            files.append(root)
        elif root.exists():
            files.extend(path for path in root.rglob("*") if path.is_file())
    artifacts = [{"path": path.as_posix(), "bytes": path.stat().st_size, "sha256": digest(path)} for path in sorted(set(files)) if path != output]
    payload = {"algorithm": "sha256", "artifact_count": len(artifacts), "artifacts": artifacts}
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"artifact_count": len(artifacts), "output": str(output)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
