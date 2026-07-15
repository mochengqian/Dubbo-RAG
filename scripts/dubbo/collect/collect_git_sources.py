#!/usr/bin/env python3
"""Freeze selected Apache repositories and emit raw document records."""

from __future__ import annotations

import argparse
import base64
import concurrent.futures
import datetime as dt
import json
import pathlib
import subprocess
import sys
import time
import urllib.request


SOURCES = {
    "apache/dubbo-website": {
        "branch": "master",
        "paths": [
            "README.md",
            "content/en/overview/mannual/golang-sdk",
            "content/en/overview/mannual/java-sdk/reference-manual/config",
            "content/en/overview/mannual/java-sdk/reference-manual/faq",
            "content/zh-cn/overview/mannual/golang-sdk",
            "content/zh-cn/overview/mannual/java-sdk/reference-manual/config",
            "content/zh-cn/overview/mannual/java-sdk/reference-manual/faq",
        ],
    },
    "apache/dubbo-go": {
        "branch": "main",
        "paths": ["README.md", "README_CN.md", "CHANGELOG.md", "doc"],
    },
    "apache/dubbo-go-pixiu": {
        "branch": "develop",
        "paths": [
            "README.md",
            "README_CN.md",
            "CHANGELOG.md",
            "CHANGELOG_CN.md",
            "docs",
            "configs",
            "docker-compose.yml",
        ],
    },
    "apache/dubbo-admin": {
        "branch": "develop",
        "paths": ["README.md", "CHANGELOG.md", "docs", "release"],
    },
}

ALLOWED_SUFFIXES = {".md", ".markdown", ".html", ".yaml", ".yml", ".properties", ".toml", ".json", ".conf", ".xml", ".go"}
MAX_FILE_BYTES = 512_000


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def gh_json(endpoint: str) -> dict[str, object]:
    result = subprocess.run(["gh", "api", endpoint], check=True, text=True, stdout=subprocess.PIPE)
    return json.loads(result.stdout)


def first_title(path: pathlib.Path, body: str) -> str:
    for line in body.splitlines():
        stripped = line.strip().lstrip("#").strip()
        if stripped and not stripped.startswith(("---", "+++", "<!--")):
            return stripped[:300]
    return path.name


def source_type(path: pathlib.Path) -> str:
    lowered = path.name.lower()
    if path.suffix.lower() == ".go":
        return "code_comment"
    if lowered.startswith("readme"):
        return "readme"
    if path.suffix.lower() in {".yaml", ".yml", ".properties", ".toml", ".json", ".conf", ".xml"}:
        return "config_example"
    if "changelog" in lowered or "release" in path.parts:
        return "release_document"
    return "documentation"


def selected(path: str, roots: list[str]) -> bool:
    return any(path == root or path.startswith(root.rstrip("/") + "/") for root in roots)


def fetch_text(repo: str, blob_sha: str, path: str, token: str) -> tuple[str, str]:
    url = f"https://api.github.com/repos/{repo}/git/blobs/{blob_sha}"
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "dubbo-rag-corpus-collector/1",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
                if payload.get("encoding") != "base64":
                    raise RuntimeError(f"unexpected blob encoding for {repo}:{path}: {payload.get('encoding')}")
                return path, base64.b64decode(str(payload["content"])).decode("utf-8")
        except Exception as error:  # the final error is raised with its exact URL/path
            last_error = error
            time.sleep(1 + attempt)
    raise RuntimeError(f"failed to fetch {url}: {last_error}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="datasets/raw/git-documents.jsonl")
    parser.add_argument("--manifest", default="datasets/manifests/git-sources.json")
    parser.add_argument("--response-dir", default="datasets/raw/api-responses")
    args = parser.parse_args()

    output = pathlib.Path(args.output)
    manifest_path = pathlib.Path(args.manifest)
    response_dir = pathlib.Path(args.response_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    response_dir.mkdir(parents=True, exist_ok=True)
    collected_at = now_utc()
    token = subprocess.run(["gh", "auth", "token"], check=True, text=True, stdout=subprocess.PIPE).stdout.strip()
    if not token:
        raise RuntimeError("gh auth token returned an empty value")
    records: list[dict[str, object]] = []
    manifest_sources: list[dict[str, object]] = []

    for repo, spec in SOURCES.items():
        owner, name = repo.split("/", 1)
        commit_response = gh_json(f"repos/{repo}/commits/{spec['branch']}")
        commit = str(commit_response["sha"])
        commit_date = str(commit_response["commit"]["committer"]["date"])
        tree = gh_json(f"repos/{repo}/git/trees/{commit}?recursive=1")
        tree_path = response_dir / f"{owner}__{name}.tree.json"
        tree_path.write_text(json.dumps(tree, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if tree.get("truncated"):
            raise RuntimeError(f"recursive tree was truncated for {repo}; refusing to claim a complete selected-path snapshot")
        repo_records = 0
        skipped_large = 0
        skipped_large_paths: list[dict[str, object]] = []
        skipped_binary_or_extension = 0
        roots = [str(item) for item in spec["paths"]]
        candidates = []
        for item in tree.get("tree") or []:
            path = str(item.get("path") or "")
            if item.get("type") != "blob" or not selected(path, roots):
                continue
            suffix = pathlib.PurePosixPath(path).suffix.lower()
            if suffix not in ALLOWED_SUFFIXES:
                skipped_binary_or_extension += 1
                continue
            size = int(item.get("size") or 0)
            if size > MAX_FILE_BYTES:
                skipped_large += 1
                skipped_large_paths.append({"path": path, "size_bytes": size})
                continue
            candidates.append((path, size, str(item.get("sha") or "")))

        fetched: dict[str, str] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as executor:
            futures = [executor.submit(fetch_text, repo, blob_sha, path, token) for path, _, blob_sha in candidates]
            for future in concurrent.futures.as_completed(futures):
                path, body = future.result()
                fetched[path] = body

        for path, size, blob_sha in sorted(candidates):
            body = fetched[path]
            if not body.strip():
                continue
            rel = pathlib.PurePosixPath(path)
            stype = source_type(rel)
            record = {
                "raw_id": f"git:{repo}:{commit}:{path}",
                "source_type": stype,
                "repository": repo,
                "source_id": path,
                "number": None,
                "title": first_title(rel, body),
                "body": body,
                "comments": [],
                "state": "published",
                "labels": [],
                "author": None,
                "created_at": None,
                "updated_at": commit_date,
                "closed_at": None,
                "merged_at": None,
                "milestone": None,
                "release_tag": None,
                "url": f"https://github.com/{repo}/blob/{commit}/{path}",
                "collected_at": collected_at,
                "upstream_commit_or_version": commit,
                "path": path,
                "size_bytes": size,
                "blob_sha": blob_sha,
            }
            records.append(record)
            repo_records += 1

        manifest_sources.append({
            "repository": repo,
            "branch": spec["branch"],
            "commit": commit,
            "commit_date": commit_date,
            "selected_paths": spec["paths"],
            "records": repo_records,
            "skipped_large": skipped_large,
            "skipped_large_paths": skipped_large_paths,
            "skipped_binary_or_extension": skipped_binary_or_extension,
            "max_file_bytes": MAX_FILE_BYTES,
            "tree_response": str(tree_path),
        })

    with output.open("w", encoding="utf-8") as handle:
        for record in sorted(records, key=lambda item: (str(item["repository"]), str(item["source_id"]))):
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    manifest = {
        "schema_version": 1,
        "collected_at": collected_at,
        "source": "github_git_tree_plus_raw_blob_at_frozen_commit",
        "output": str(output),
        "record_count": len(records),
        "sources": manifest_sources,
        "truncation": {
            "condition": "selected paths, text extensions, and files <= 512000 bytes",
            "reason": "bounded two-day reproducible corpus focused on Dubbo Go, Pixiu, and Admin documentation/configuration",
            "possible_bias": "excludes unrelated website sections, most source code comments, binaries, and oversized generated documents",
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"records": len(records), "manifest": str(manifest_path), "output": str(output)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
