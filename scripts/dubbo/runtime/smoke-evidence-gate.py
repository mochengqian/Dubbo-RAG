#!/usr/bin/env python3
"""Exercise allow/refuse paths through the real SSE endpoint without emitting credentials."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import time
import urllib.parse
import urllib.request


def login(base_url: str) -> str:
    payload = json.dumps({
        "username": os.getenv("RAG_SMOKE_USERNAME", "admin"),
        "password": os.getenv("RAG_SMOKE_PASSWORD", "admin"),
    }).encode()
    request = urllib.request.Request(
        f"{base_url}/auth/login",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return str(json.loads(response.read())["data"]["token"])


def call_sse(base_url: str, token: str, question: str) -> dict:
    url = f"{base_url}/rag/v3/chat?{urllib.parse.urlencode({'question': question})}"
    request = urllib.request.Request(url, headers={"Authorization": token, "Accept": "text/event-stream"})
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=240) as response:
        raw = response.read().decode("utf-8")
    elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
    events: list[dict] = []
    current_event = "message"
    for line in raw.splitlines():
        normalized_line = line.lstrip()
        if normalized_line.startswith("event:"):
            current_event = normalized_line.removeprefix("event:").strip()
        elif normalized_line.startswith("data:"):
            value = normalized_line.removeprefix("data:").strip()
            try:
                data = json.loads(value)
            except json.JSONDecodeError:
                data = value
            events.append({"event": current_event, "data": data})
    evidence = next((event["data"] for event in events if event["event"] == "evidence"), None)
    answer = "".join(
        str(event["data"].get("delta", event["data"].get("content", "")))
        for event in events
        if event["event"] == "message"
        and isinstance(event["data"], dict)
        and event["data"].get("type") == "response"
    )
    return {
        "question": question,
        "elapsed_ms": elapsed_ms,
        "evidence": evidence,
        "answer": answer,
        "raw_sse": raw,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default=os.getenv("RAG_BASE_URL", "http://127.0.0.1:9090/api/ragent"))
    parser.add_argument("--output", default="evidence/logs/evidence-gate-sse-smoke.json")
    parser.add_argument("--allow-question", default="What is the status of dubbo-admin issue #1178?")
    parser.add_argument("--refuse-question", default="How do I bake sourdough bread?")
    args = parser.parse_args()

    token = login(args.base_url)
    allow = call_sse(args.base_url, token, args.allow_question)
    refuse = call_sse(args.base_url, token, args.refuse_question)
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    record = {"allow": allow, "refuse": refuse}
    output.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if not allow["evidence"] or not allow["evidence"].get("answerAllowed"):
        raise RuntimeError(f"allow path did not emit an admitted evidence decision; raw prefix={allow['raw_sse'][:500]!r}")
    if not allow["evidence"].get("usedChunkIds") or not allow["evidence"].get("citationUrls"):
        raise RuntimeError("allow path emitted no structured citation")
    answer_citations = re.findall(r"\[([A-Za-z0-9][A-Za-z0-9._:-]{3,})\]", allow["answer"])
    invalid_citations = sorted(set(answer_citations) - set(allow["evidence"]["usedChunkIds"]))
    if not answer_citations or invalid_citations:
        raise RuntimeError(
            f"allow answer citation constraint failed; citations={answer_citations}, invalid={invalid_citations}"
        )
    if not refuse["evidence"] or refuse["evidence"].get("answerAllowed"):
        raise RuntimeError("refuse path was not rejected by the evidence gate")
    if "证据不足" not in refuse["answer"]:
        raise RuntimeError("refuse path did not return the deterministic refusal text")

    print(json.dumps({
        "status": "success",
        "output": str(output),
        "allow": {
            "elapsed_ms": allow["elapsed_ms"],
            "used_chunk_ids": allow["evidence"]["usedChunkIds"],
            "citation_urls": allow["evidence"]["citationUrls"],
            "answer_citation_ids": answer_citations,
            "answer_chars": len(allow["answer"]),
        },
        "refuse": {
            "elapsed_ms": refuse["elapsed_ms"],
            "refusal_reason": refuse["evidence"].get("refusalReason"),
            "answer": refuse["answer"],
        },
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
