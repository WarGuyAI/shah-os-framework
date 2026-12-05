"""Append-only audit log. Each entry includes the hash of the one before it."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


class AuditLog:
    def __init__(self) -> None:
        self.entries: List[Dict[str, Any]] = []

    def record(self, actor: str, action: str, detail: Dict[str, Any]) -> Dict[str, Any]:
        prev = self.entries[-1]["hash"] if self.entries else "0" * 64
        body = {"n": len(self.entries) + 1, "actor": actor, "action": action, "detail": detail, "prev": prev}
        body["hash"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        self.entries.append(body)
        return body

    def verify(self) -> bool:
        """True if no entry was changed, removed or reordered."""
        prev = "0" * 64
        for e in self.entries:
            body = {k: e[k] for k in ("n", "actor", "action", "detail", "prev")}
            if e["prev"] != prev:
                return False
            if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != e["hash"]:
                return False
            prev = e["hash"]
        return True
