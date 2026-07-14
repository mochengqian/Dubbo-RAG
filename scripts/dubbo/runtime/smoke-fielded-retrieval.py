#!/usr/bin/env python3
"""Call the real retrieval-only API without printing credentials or auth tokens."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import urllib.parse
import urllib.request


def request_json(url: str, payload: dict[str, str] | None = None, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = token
    body = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=body, headers=headers, method="POST" if body else "GET")
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--question", default="What is the status of dubbo-admin issue #1178?")
    parser.add_argument("--output", default="evidence/logs/fielded-retrieval-smoke.json")
    parser.add_argument("--base-url", default=os.getenv("RAG_BASE_URL", "http://127.0.0.1:9090/api/ragent"))
    args = parser.parse_args()

    login = request_json(f"{args.base_url}/auth/login", {
        "username": os.getenv("RAG_SMOKE_USERNAME", "admin"),
        "password": os.getenv("RAG_SMOKE_PASSWORD", "admin"),
    })
    token = str(login["data"]["token"])
    query = urllib.parse.urlencode({"question": args.question})
    response = request_json(f"{args.base_url}/rag/eval?{query}", token=token)
    record = {"question": args.question, "response": response}
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main()
