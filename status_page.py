"""Validate a local service inventory and export a static HTML status page."""
import argparse
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import sys

LEVELS = {"operational": 0, "maintenance": 1, "degraded": 2, "partial_outage": 3, "major_outage": 4}
INCIDENT_STATES = {"investigating", "identified", "monitoring", "resolved"}


def label(value, maximum=200, multiline=False):
    if (not isinstance(value, str) or not value.strip() or len(value) > maximum
            or not all(c.isprintable() or (multiline and c == "\n") for c in value)):
        raise ValueError("missing or invalid text field")
    return value.strip()


def timestamp(value):
    stamp = datetime.fromisoformat(label(value, 64).replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("incident time requires a timezone")
    return stamp.astimezone(timezone.utc)


def read(path):
    with path.open("rb") as f:
        raw = f.read(262145)
    if len(raw) > 262144:
        raise ValueError("inventory exceeds 256 KiB")
    body = json.loads(raw)
    if not isinstance(body, dict):
        raise ValueError("inventory must be an object")
    title = label(body.get("title"), 100)
    rows, history = body.get("services"), body.get("incidents", [])
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValueError("provide 1–100 services")
    if not isinstance(history, list) or len(history) > 100:
        raise ValueError("invalid incident history (maximum 100)")
    services = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid service record")
        name, state = label(row.get("name")), label(row.get("status"))
        if name.casefold() in {key.casefold() for key in services} or state not in LEVELS:
            raise ValueError("duplicate service name or unknown status")
        services[name] = state
    incidents = []
    for row in history:
        if not isinstance(row, dict):
            raise ValueError("invalid incident record")
        state = label(row.get("status"))
        if state not in INCIDENT_STATES:
            raise ValueError("unknown incident status")
        started = timestamp(row.get("started_at"))
        updated = timestamp(row.get("updated_at", row.get("started_at")))
        if updated < started:
            raise ValueError("incident update precedes its start")
        incidents.append((started, updated, label(row.get("title")), state, label(row.get("summary"), 2000, True)))
    return title, services, sorted(incidents, key=lambda x: x[0], reverse=True)


def display(state):
    return state.replace("_", " ").capitalize()


def render(title, services, incidents):
    levels = max(services.values(), key=LEVELS.__getitem__)
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{escape(title)}</title>",
        "<style>body{font:1rem system-ui;max-width:54rem;padding:0 1rem;margin:2rem auto;color:#142640;background:#f1f5fa}"
        "section,article{background:white;border-radius:.5rem;padding:1rem;margin:1rem 0}"
        "ul{padding-left:1.2rem}time{font-family:monospace}p.summary{white-space:pre-wrap}</style></head><body>",
        f"<h1>{escape(title)}</h1><p><strong>Overall:</strong> {display(levels)}</p>",
        "<p>Static snapshot from a supplied inventory. Not a live availability check.</p>",
        "<section><h2>Services</h2><ul>",
    ]
    parts += [f"<li>{escape(name)}: <strong>{display(state)}</strong></li>" for name, state in services.items()]
    parts += ["</ul></section><section><h2>Incident history</h2>"]
    if not incidents:
        parts.append("<p>No incidents in this snapshot.</p>")
    for started, updated, name, state, summary in incidents:
        start, last = started.isoformat(), updated.isoformat()
        parts.append(f'<article><h3>{escape(name)}</h3><p>{display(state)} · start '
                     f'<time datetime="{start}">{start}</time> · updated <time datetime="{last}">{last}</time></p>'
                     f'<p class="summary">{escape(summary)}</p></article>')
    return "\n".join(parts + ["</section></body></html>"]) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path, help="new HTML file")
    a = p.parse_args()
    try:
        page = render(*read(a.input))
        with a.output.open("x", encoding="utf-8") as f:
            f.write(page)
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        print(f"Cannot build status page: {exc}", file=sys.stderr)
        return 2
    print("Static status page saved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
