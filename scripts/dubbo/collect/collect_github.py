#!/usr/bin/env python3
"""Collect bounded Issue, PR, Release, and comment data via authenticated gh GraphQL."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import sys


REPOSITORIES = ["apache/dubbo-go", "apache/dubbo-go-pixiu", "apache/dubbo-admin"]
QUERY = r"""
query($owner:String!,$name:String!,$limit:Int!,$commentLimit:Int!,$releaseLimit:Int!) {
  rateLimit { limit remaining used resetAt cost }
  repository(owner:$owner,name:$name) {
    nameWithOwner url
    defaultBranchRef { name target { ... on Commit { oid committedDate } } }
    issues(first:$limit,orderBy:{field:UPDATED_AT,direction:DESC}) {
      totalCount pageInfo { hasNextPage endCursor }
      nodes {
        number title body state stateReason url createdAt updatedAt closedAt
        author { login } milestone { title }
        labels(first:30) { nodes { name } }
        comments(first:$commentLimit) { totalCount nodes { body createdAt updatedAt authorAssociation author { login } url } }
      }
    }
    pullRequests(first:$limit,orderBy:{field:UPDATED_AT,direction:DESC}) {
      totalCount pageInfo { hasNextPage endCursor }
      nodes {
        number title body state url createdAt updatedAt closedAt mergedAt isDraft
        author { login } milestone { title } baseRefName headRefName
        mergeCommit { oid }
        labels(first:30) { nodes { name } }
        comments(first:$commentLimit) { totalCount nodes { body createdAt updatedAt authorAssociation author { login } url } }
        closingIssuesReferences(first:20) { totalCount nodes { number url } }
      }
    }
    releases(first:$releaseLimit) {
      totalCount pageInfo { hasNextPage endCursor }
      nodes { name tagName description url createdAt publishedAt isDraft isPrerelease author { login } }
    }
  }
}
"""


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def gh_json(args: list[str]) -> dict[str, object]:
    result = subprocess.run(["gh", "api", *args], check=True, text=True, stdout=subprocess.PIPE)
    return json.loads(result.stdout)


def author(node: dict[str, object]) -> str | None:
    value = node.get("author")
    return value.get("login") if isinstance(value, dict) else None


def comments(connection: object) -> tuple[list[dict[str, object]], int]:
    if not isinstance(connection, dict):
        return [], 0
    output = []
    for node in connection.get("nodes") or []:
        output.append({
            "body": node.get("body") or "",
            "author": author(node),
            "author_association": node.get("authorAssociation"),
            "created_at": node.get("createdAt"),
            "updated_at": node.get("updatedAt"),
            "url": node.get("url"),
        })
    return output, int(connection.get("totalCount") or 0)


def base_record(repo: str, node: dict[str, object], source_type: str, commit: str, collected_at: str) -> dict[str, object]:
    item_comments, comment_total = comments(node.get("comments"))
    milestone = node.get("milestone")
    labels = node.get("labels") or {}
    return {
        "raw_id": f"github:{repo}:{source_type}:{node.get('number')}",
        "source_type": source_type,
        "repository": repo,
        "source_id": str(node.get("number")),
        "number": node.get("number"),
        "title": node.get("title") or "",
        "body": node.get("body") or "",
        "comments": item_comments,
        "comments_total": comment_total,
        "comments_collected": len(item_comments),
        "state": str(node.get("state") or "").lower(),
        "state_reason": node.get("stateReason"),
        "labels": [item.get("name") for item in labels.get("nodes") or []],
        "author": author(node),
        "created_at": node.get("createdAt"),
        "updated_at": node.get("updatedAt"),
        "closed_at": node.get("closedAt"),
        "merged_at": node.get("mergedAt"),
        "milestone": milestone.get("title") if isinstance(milestone, dict) else None,
        "release_tag": None,
        "url": node.get("url"),
        "collected_at": collected_at,
        "upstream_commit_or_version": commit,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="datasets/raw/github-records.jsonl")
    parser.add_argument("--response-dir", default="datasets/raw/api-responses")
    parser.add_argument("--manifest", default="datasets/manifests/github-collection.json")
    parser.add_argument("--limit", type=int, default=40)
    parser.add_argument("--comment-limit", type=int, default=20)
    args = parser.parse_args()
    if not 1 <= args.limit <= 100 or not 1 <= args.comment_limit <= 100:
        parser.error("limits must be between 1 and 100")

    output = pathlib.Path(args.output)
    response_dir = pathlib.Path(args.response_dir)
    manifest_path = pathlib.Path(args.manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    response_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    collected_at = now_utc()
    rate_before = gh_json(["rate_limit"])
    records: list[dict[str, object]] = []
    sources = []

    for repo in REPOSITORIES:
        owner, name = repo.split("/", 1)
        response = gh_json([
            "graphql", "-F", f"owner={owner}", "-F", f"name={name}",
            "-F", f"limit={args.limit}", "-F", f"commentLimit={args.comment_limit}",
            "-F", "releaseLimit=100", "-f", f"query={QUERY}",
        ])
        response_path = response_dir / f"{owner}__{name}.graphql.json"
        response_path.write_text(json.dumps(response, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if response.get("errors"):
            raise RuntimeError(f"GraphQL errors for {repo}: {response['errors']}")
        repository = response["data"]["repository"]
        branch_ref = repository["defaultBranchRef"]
        commit = branch_ref["target"]["oid"]

        for node in repository["issues"]["nodes"]:
            records.append(base_record(repo, node, "issue", commit, collected_at))
        for node in repository["pullRequests"]["nodes"]:
            record = base_record(repo, node, "pull_request", commit, collected_at)
            closing = node.get("closingIssuesReferences") or {}
            record.update({
                "is_draft": bool(node.get("isDraft")),
                "base_ref": node.get("baseRefName"),
                "head_ref": node.get("headRefName"),
                "merge_commit": (node.get("mergeCommit") or {}).get("oid"),
                "closing_issue_numbers": [item.get("number") for item in closing.get("nodes") or []],
                "closing_issues_total": int(closing.get("totalCount") or 0),
            })
            records.append(record)
        for node in repository["releases"]["nodes"]:
            tag = node.get("tagName")
            records.append({
                "raw_id": f"github:{repo}:release:{tag}",
                "source_type": "release",
                "repository": repo,
                "source_id": str(tag),
                "number": None,
                "title": node.get("name") or tag or "",
                "body": node.get("description") or "",
                "comments": [],
                "comments_total": 0,
                "comments_collected": 0,
                "state": "draft" if node.get("isDraft") else "published",
                "labels": ["prerelease"] if node.get("isPrerelease") else [],
                "author": author(node),
                "created_at": node.get("createdAt"),
                "updated_at": node.get("publishedAt"),
                "closed_at": None,
                "merged_at": None,
                "milestone": None,
                "release_tag": tag,
                "url": node.get("url"),
                "collected_at": collected_at,
                "upstream_commit_or_version": commit,
            })

        sources.append({
            "repository": repo,
            "default_branch": branch_ref["name"],
            "commit": commit,
            "commit_date": branch_ref["target"]["committedDate"],
            "issues": {"total": repository["issues"]["totalCount"], "collected": len(repository["issues"]["nodes"])},
            "pull_requests": {"total": repository["pullRequests"]["totalCount"], "collected": len(repository["pullRequests"]["nodes"])},
            "releases": {"total": repository["releases"]["totalCount"], "collected": len(repository["releases"]["nodes"])},
            "graphql_rate": response["data"]["rateLimit"],
            "raw_response": str(response_path),
        })

    with output.open("w", encoding="utf-8") as handle:
        for record in sorted(records, key=lambda item: (str(item["repository"]), str(item["source_type"]), str(item["source_id"]))):
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    rate_after = gh_json(["rate_limit"])
    manifest = {
        "schema_version": 1,
        "collected_at": collected_at,
        "source": "github_graphql_authenticated_via_gh",
        "output": str(output),
        "record_count": len(records),
        "issue_pr_limit_per_repository": args.limit,
        "comment_limit_per_record": args.comment_limit,
        "sources": sources,
        "rate_limit_before": rate_before.get("resources", {}).get("core"),
        "rate_limit_after": rate_after.get("resources", {}).get("core"),
        "truncation": {
            "order": "UPDATED_AT DESC",
            "condition": f"latest {args.limit} issues and {args.limit} pull requests per repository; first {args.comment_limit} comments per record; up to 100 releases",
            "reason": "bounded two-day collection and independent evidence verification budget",
            "possible_bias": "over-represents recently active work; long discussions may omit conclusions after the comment cap",
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"records": len(records), "manifest": str(manifest_path), "output": str(output)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
