#!/usr/bin/env python3
"""
Validate data/disclosures.json, compute 30-day/45-day/7-day CVD countdowns,
and generate docs/data/computed.json + STATUS_BOARD.md.

Zero external dependencies (Python 3.10+ stdlib only).
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_PATH = REPO_ROOT / "data" / "disclosures.json"
COMPUTED_OUT = REPO_ROOT / "docs" / "data" / "computed.json"
STATUS_BOARD_OUT = REPO_ROOT / "STATUS_BOARD.md"

VALID_SEVERITIES = ("critical", "high", "medium", "low")
VALID_STATUSES = ("sos_needed", "triage_claimed", "mitigation_live", "patched", "disclosed")

# Guardrail: prevent accidental posting of raw exploit payloads or private keys in public coordination metadata
FORBIDDEN_SNIPPETS = (
    r"-----BEGIN [A-Z ]+PRIVATE KEY-----",
    r"\b(?:curl|wget)\s+https?://.*\|\s*(?:ba)?sh\b",
    r"nc\s+-e\s+/bin/(?:ba)?sh",
    r"/dev/tcp/\d+\.\d+\.\d+\.\d+/\d+",
)


def compute_window_days(severity: str, actively_exploited: bool) -> int:
    if actively_exploited:
        return 7
    if severity in ("critical", "high"):
        return 30
    return 45


def validate_entry(entry: dict[str, Any], index: int) -> list[str]:
    errors: list[str] = []
    required = ("id", "project", "repo_url", "severity", "reported_date", "status", "summary")
    for field in required:
        if not entry.get(field):
            errors.append(f"Entry #{index}: missing required field '{field}'")

    severity = str(entry.get("severity", "")).lower()
    if severity not in VALID_SEVERITIES:
        errors.append(f"Entry #{index} ({entry.get('id')}): invalid severity '{severity}'")

    status = str(entry.get("status", "")).lower()
    if status not in VALID_STATUSES:
        errors.append(f"Entry #{index} ({entry.get('id')}): invalid status '{status}'")

    reported_str = str(entry.get("reported_date", ""))
    try:
        datetime.date.fromisoformat(reported_str)
    except ValueError:
        errors.append(f"Entry #{index} ({entry.get('id')}): reported_date must be YYYY-MM-DD, got '{reported_str}'")

    summary = str(entry.get("summary", ""))
    for pat in FORBIDDEN_SNIPPETS:
        if re.search(pat, summary, flags=re.IGNORECASE):
            errors.append(
                f"Entry #{index} ({entry.get('id')}): summary appears to contain sensitive payload/key material — remove before publishing"
            )

    mit_path = entry.get("mitigation_path")
    if mit_path:
        full_mit = REPO_ROOT / mit_path
        if not full_mit.is_file():
            errors.append(f"Entry #{index} ({entry.get('id')}): mitigation_path does not exist: '{mit_path}'")

    return errors


def compute_board(
    raw: dict[str, Any],
    today: datetime.date | None = None,
    strip_examples: bool = False,
) -> dict[str, Any]:
    ref_today = today or datetime.datetime.now(datetime.timezone.utc).date()
    effective_date = datetime.date.fromisoformat(raw.get("policy_effective_date", "2027-01-01"))
    days_until_policy = (effective_date - ref_today).days

    entries = raw.get("entries", [])
    all_errors: list[str] = []
    for idx, entry in enumerate(entries):
        all_errors.extend(validate_entry(entry, idx))
    if all_errors:
        raise ValueError("Validation failed:\n" + "\n".join(f"  - {e}" for e in all_errors))

    computed_entries: list[dict[str, Any]] = []
    for entry in entries:
        if strip_examples and entry.get("is_example", False):
            continue

        severity = entry["severity"].lower()
        actively_exploited = bool(entry.get("actively_exploited", False))
        window_days = compute_window_days(severity, actively_exploited)
        reported = datetime.date.fromisoformat(entry["reported_date"])
        deadline = reported + datetime.timedelta(days=window_days)
        escalation = reported + datetime.timedelta(days=min(15, window_days))
        days_remaining = (deadline - ref_today).days
        status = entry["status"].lower()

        if status == "patched":
            urgency = "patched"
        elif status == "disclosed":
            urgency = "disclosed"
        elif days_remaining <= 7:
            urgency = "critical_clock"
        elif days_remaining <= 15:
            urgency = "warning_clock"
        else:
            urgency = "active_clock"

        computed_entries.append({
            **entry,
            "severity": severity,
            "status": status,
            "window_days": window_days,
            "escalation_date": escalation.isoformat(),
            "disclosure_deadline": deadline.isoformat(),
            "days_remaining": days_remaining,
            "urgency": urgency,
        })

    # Sort: non-patched first, then lowest days_remaining first
    computed_entries.sort(
        key=lambda e: (
            1 if e["status"] in ("patched", "disclosed") else 0,
            e["days_remaining"],
            e["id"],
        )
    )

    counts = {
        "total": len(computed_entries),
        "sos_needed": sum(1 for e in computed_entries if e["status"] == "sos_needed"),
        "triage_claimed": sum(1 for e in computed_entries if e["status"] == "triage_claimed"),
        "mitigation_live": sum(1 for e in computed_entries if e["status"] == "mitigation_live"),
        "patched": sum(1 for e in computed_entries if e["status"] == "patched"),
        "critical_clock": sum(1 for e in computed_entries if e["urgency"] == "critical_clock"),
    }

    return {
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "reference_date": ref_today.isoformat(),
        "policy_effective_date": effective_date.isoformat(),
        "days_until_policy": days_until_policy,
        "counts": counts,
        "entries": computed_entries,
    }


def render_status_markdown(board: dict[str, Any]) -> str:
    c = board["counts"]
    policy_note = (
        f"**{board['days_until_policy']} days** until Jan 1, 2027 30-day CVD policy activation"
        if board["days_until_policy"] > 0
        else "**LIVE** — 30-day CVD disclosure clocks are active"
    )
    lines = [
        "# OSS 30-Day CVD Live Status Board",
        "",
        f"> Updated: `{board['reference_date']}` | Policy Clock: {policy_note}",
        "",
        f"- **Tracked Cases:** {c['total']} | **SOS Needed:** {c['sos_needed']} | **Triage Claimed:** {c['triage_claimed']} | **Mitigation Live:** {c['mitigation_live']} | **Patched:** {c['patched']}",
        "",
        "| ID | Project | Severity | Window | Deadline | Days Left | Status | Help Needed |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for e in board["entries"]:
        help_str = ", ".join(e.get("help_needed") or []) or "—"
        days_str = f"{e['days_remaining']}d" if e["days_remaining"] >= 0 else f"EXPIRED ({e['days_remaining']}d)"
        lines.append(
            f"| `{e['id']}` | [{e['project']}]({e['repo_url']}) | `{e['severity'].upper()}` | "
            f"{e['window_days']}d | `{e['disclosure_deadline']}` | **{days_str}** | "
            f"`{e['status']}` | {help_str} |"
        )
    lines.append("")
    lines.append("*Never submit unpatched exploit payloads or private PoCs to this repository.*")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate & build OSS 30-Day CVD Tracker board.")
    parser.add_argument("--today", default=None, help="Override reference date (YYYY-MM-DD) for testing")
    parser.add_argument("--strip-examples", action="store_true", help="Exclude is_example=true demo entries")
    parser.add_argument("--check-only", action="store_true", help="Validate only without writing outputs")
    args = parser.parse_args(argv)

    raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    today = datetime.date.fromisoformat(args.today) if args.today else None
    board = compute_board(raw, today=today, strip_examples=args.strip_examples)

    if not args.check_only:
        COMPUTED_OUT.parent.mkdir(parents=True, exist_ok=True)
        COMPUTED_OUT.write_text(json.dumps(board, indent=2) + "\n", encoding="utf-8")
        STATUS_BOARD_OUT.write_text(render_status_markdown(board), encoding="utf-8")
        print(f"Built {COMPUTED_OUT} and {STATUS_BOARD_OUT} ({board['counts']['total']} entries).")
    else:
        print(f"Validation OK ({board['counts']['total']} entries).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
