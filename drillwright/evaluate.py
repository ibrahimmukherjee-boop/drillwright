from __future__ import annotations

import json
import re
from typing import Any


def _extract_json(text: str) -> dict[str, Any] | None:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def score_record(discipline: str, expected: dict[str, Any], predicted_text: str) -> dict[str, Any]:
    predicted = _extract_json(predicted_text) or {}
    if discipline == "appsec_vuln_loc":
        exp = [str(x) for x in expected.get("ranked_files", [])]
        pred = [str(x) for x in predicted.get("ranked_files", [])]
        if not exp:
            return {"ok": False, "metric": "top1", "score": 0.0, "detail": "empty expected"}
        hit = bool(pred) and pred[0] == exp[0]
        overlap = len(set(exp) & set(pred)) / max(len(set(exp)), 1)
        return {
            "ok": hit,
            "metric": "top1_and_jaccard",
            "score": (1.0 if hit else 0.0) * 0.7 + overlap * 0.3,
            "detail": {"expected_top": exp[0], "predicted_top": pred[0] if pred else None, "jaccard": overlap},
        }
    # Generic: key overlap heuristic
    exp_keys = set(expected.keys())
    pred_keys = set(predicted.keys())
    if not exp_keys:
        return {"ok": bool(predicted), "metric": "nonempty", "score": 1.0 if predicted else 0.0, "detail": {}}
    overlap = len(exp_keys & pred_keys) / len(exp_keys)
    return {"ok": overlap >= 0.5, "metric": "key_overlap", "score": overlap, "detail": {"overlap": overlap}}
