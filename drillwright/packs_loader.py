from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

PACKS_DIR = Path(__file__).resolve().parent / "packs"


def list_packs() -> list[dict[str, Any]]:
    packs = []
    for path in sorted(PACKS_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        data["_path"] = str(path)
        data.setdefault("id", path.stem)
        packs.append(data)
    return packs


def load_pack(discipline: str) -> dict[str, Any]:
    path = PACKS_DIR / f"{discipline}.yaml"
    if not path.exists():
        available = ", ".join(p["id"] for p in list_packs()) or "(none)"
        raise FileNotFoundError(f"Unknown discipline '{discipline}'. Available: {available}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    data.setdefault("id", discipline)
    return data
