"""Persist compact inter-agent notifications from committed Scribe transitions."""
from functools import cache
import json
from pathlib import Path

from qualify import require


@cache
def lexicon(name):
    path = Path(__file__).resolve().parents[1] / "lexicons" / f"{name}-v1.json"
    return json.loads(path.read_text(encoding="utf-8"))


def record_notification(state, receipt, encoder=None):
    request_id = receipt["RequestId"]
    notifications = state.get("agentNotifications", {})
    if request_id in notifications:
        require(notifications[request_id]["sha256"] == receipt["Sha256"], "agent notification receipt changed")
        return

    entry = json.loads(receipt["Content"])
    change, control, destination = entry["Change"], entry["Control"], entry["Notify"]
    recipient = {"PM": control["Manager"], "Worker": control["Worker"]}.get(destination, destination)

    kind, purpose = change["Kind"], control.get("PlanningPurpose")
    name = "core"
    if kind == "planning" and purpose == "architecture":
        name = "architecture"
    elif kind == "verification" or (kind == "planning" and purpose == "verification-design"):
        name = "verification"
    elif kind == "integration":
        name = "application"

    if encoder is None:
        term = lexicon(name).get(change["Target"])
        if term is None and name != "core":
            name = "core"
            term = lexicon(name).get(change["Target"])
        message = f"{name}/1 {term['symbol']}" if term is not None else None
    else:
        message = encoder(change, recipient)
    if message is not None:
        state.setdefault("agentNotifications", {})[request_id] = dict(
            address=receipt["Address"], revision=receipt["Revision"], sha256=receipt["Sha256"],
            to=recipient, message=message)


def read_notification(state, actor, payload):
    require(payload.keys() == {"requestId"} and isinstance(payload["requestId"], str)
            and payload["requestId"].startswith("transition/") and payload["requestId"][len("transition/"):].strip(),
            "provide the exact transition journal request ID")
    notification = state.get("agentNotifications", {}).get(payload["requestId"])
    if notification and actor in ("agent/pm", "agent/scribe", notification["to"]):
        return notification
    return None
