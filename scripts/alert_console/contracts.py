"""独立的告警事件契约；供 HTTP、业务与存储校验复用。"""

import hashlib
import json
import re
from uuid import UUID

from scripts.observability_dashboard import utc, utc_label

HEX40 = re.compile(r"[a-f0-9]{40}")
HEX64 = re.compile(r"[a-f0-9]{64}")


def identity(event):
    value = {key: event[key] for key in ("version", "skill_id", "at", "state")}
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def validate_event(event, key, *, check_identity=True):
    if (
        not isinstance(event, dict)
        or set(event) != {"event_id", "version", "skill_id", "at", "state", "panel"}
        or any(not isinstance(value, str) for value in event.values())
    ):
        raise ValueError("告警字段无效")
    if (
        not HEX40.fullmatch(event["version"])
        or not HEX64.fullmatch(event["event_id"])
        or key != event["event_id"]
        or str(UUID(event["skill_id"])) != event["skill_id"]
        or event["state"] not in {"firing", "resolved"}
        or utc_label(utc(event["at"])) != event["at"]
        or len(event["panel"]) > 256
        or (check_identity and identity(event) != key)
    ):
        raise ValueError("告警字段无效")
