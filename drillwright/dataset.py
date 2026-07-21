from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_record(
    discipline: str,
    task: str,
    input_obj: dict[str, Any],
    output_obj: dict[str, Any] | None = None,
    meta: dict[str, Any] | None = None,
    record_id: str | None = None,
) -> dict[str, Any]:
    return {
        "id": record_id or f"{discipline}-{uuid.uuid4().hex[:8]}",
        "discipline": discipline,
        "task": task,
        "input": input_obj,
        "output": output_obj or {},
        "meta": {
            "created_at": utc_now(),
            "source": "manual",
            "license": "internal",
            "pii": False,
            **(meta or {}),
        },
    }


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def append_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("a", encoding="utf-8") as fh:
        for record in records:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    return count


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as fh:
        for record in records:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    return count


def to_sft_messages(record: dict[str, Any], system_prompt: str) -> dict[str, Any]:
    user = json.dumps(record.get("input", {}), ensure_ascii=False, indent=2)
    assistant = json.dumps(record.get("output", {}), ensure_ascii=False, indent=2)
    return {
        "id": record.get("id"),
        "discipline": record.get("discipline"),
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user},
            {"role": "assistant", "content": assistant},
        ],
    }


def to_prompt_completion(record: dict[str, Any], system_prompt: str) -> dict[str, Any]:
    user = json.dumps(record.get("input", {}), ensure_ascii=False, indent=2)
    return {
        "id": record.get("id"),
        "discipline": record.get("discipline"),
        "prompt": f"{system_prompt}\n\nUSER:\n{user}\n\nASSISTANT:\n",
        "completion": json.dumps(record.get("output", {}), ensure_ascii=False, indent=2),
    }
