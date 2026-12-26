"""Local configuration and dry-run routing for one-to-one chat pairs."""
from __future__ import annotations
import json
import os
import tempfile
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

@dataclass(frozen=True)
class Pair:
    wechat: str
    whatsapp: str
    def __post_init__(self):
        for name in (self.wechat, self.whatsapp):
            if not isinstance(name, str) or not name.strip() or len(name) > 200:
                raise ValueError("Each conversation needs a non-empty name (max 200 characters).")
            if any(ord(c) < 32 for c in name):
                raise ValueError("Conversation names must be single-line text.")

def store_pairs(path: Path, pairs: list[Pair]) -> None:
    # Only selected conversation labels are saved; no chat history or credentials.
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="pairs-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump([asdict(p) for p in pairs], f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def load_pairs(path: Path) -> list[Pair]:
    if not path.exists():
        return []
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list):
        raise ValueError("Invalid configuration.")
    pairs = [Pair(**item) for item in value]
    if len(set(pairs)) != len(pairs):
        raise ValueError("Duplicate pair.")
    return pairs

def add_pair(pairs: list[Pair], pair: Pair, replace: int | None = None) -> list[Pair]:
    result = list(pairs)
    if replace is not None:
        result.pop(replace)
    # Distinct, one-to-one endpoints. No ambiguous fan-out.
    if any(p.wechat.casefold() == pair.wechat.casefold() or
           p.whatsapp.casefold() == pair.whatsapp.casefold() for p in result):
        raise ValueError("One conversation cannot be linked to two destinations.")
    if replace is None:
        result.append(pair)
    else:
        result.insert(replace, pair)
    return result

@dataclass(frozen=True)
class Preview:
    message_id: str
    source: str
    destination: str
    destination_name: str
    message: str

class DryRunRouter:
    """Routing only. It never accesses or sends to either messaging application."""
    def __init__(self):
        self.active: Pair | None = None
        self.seen: set[tuple[Pair, str, str]] = set()

    def start(self, pair: Pair):
        self.active = pair

    def pause(self):
        self.active = None

    def preview(self, origin: str, message: str, message_id: str | None = None,
                forwarded: bool = False) -> Preview | None:
        if self.active is None:
            raise ValueError("Select a pair and start preview mode.")
        if origin not in ("WeChat", "WhatsApp"):
            raise ValueError("Invalid source.")
        if not isinstance(message, str) or not message.strip() or len(message) > 10000:
            raise ValueError("Enter text (1–10,000 characters).")
        if forwarded:
            return None
        message_id = message_id or uuid.uuid4().hex
        if len(message_id) > 256:
            raise ValueError("Invalid message ID.")
        key = (self.active, origin, message_id)
        if key in self.seen:
            return None
        self.seen.add(key)
        destination = "WhatsApp" if origin == "WeChat" else "WeChat"
        name = self.active.whatsapp if destination == "WhatsApp" else self.active.wechat
        return Preview(message_id, origin, destination, name, message)


def detection_summary(path):
    """Summarize UI Automation observations without inferring chat access."""
    import json
    windows = json.loads(path.read_text(encoding="utf-8-sig"))["windows"]
    if not isinstance(windows, list):
        raise ValueError("Invalid window list")
    lines = []
    for app in ("WeChat", "WhatsApp"):
        matches = [w for w in windows if w["app"] == app]
        if not matches:
            lines.append(f"{app}: No matching window found. Open the app and retry.")
            continue
        lines.append(f"{app}: Detected ({len(matches)} window(s)).")
        if all(w["controls"] > 0 and w["control_types"] and
               set(w["control_types"]) <= {"ControlType.Window", "ControlType.Pane"}
               for w in matches):
            lines.append("Only windows and panes visible. Open a chat and retry.")
    return "\n".join(lines)
