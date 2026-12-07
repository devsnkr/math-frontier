#!/usr/bin/env python3
"""Research ledger for math-frontier campaigns.

The ledger is the shared memory that turns a set of agents into a team: every agent
reads it before starting and appends to it when it finishes, so nobody re-walks a
path that already died.

Storage is append-only JSONL (`ledger.jsonl`) so concurrent agents can write without
clobbering each other. Mutations (level changes, status updates) are appended as new
entries referencing the original id; `load()` folds them.

CLI:
    ledger.py add    --campaign DIR --type LEMMA --author prover --statement "..." [...]
    ledger.py list   --campaign DIR [--type T] [--min-level V1] [--status open]
    ledger.py brief  --campaign DIR          # the context block agents get spawned with
    ledger.py update --campaign DIR --id ID --level V3 [--note "..."]
    ledger.py stats  --campaign DIR
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from typing import Any

ENTRY_TYPES = [
    "LEMMA",          # an established mathematical statement
    "CLAIM",          # an asserted result, not yet adversarially tested
    "CONSTRUCTION",   # an explicit object (possibly a counterexample)
    "DEADEND",        # an approach that failed, WITH the reason
    "BARRIER",        # a no-go theorem excluding a class of approaches
    "REFERENCE",      # a real, retrieved citation
    "OPEN_THREAD",    # something worth trying next
    "QUESTION",       # a gap needing human or further agent attention
    "DATA",            # computational output
    "UNFINISHED",     # work STARTED but not completed — agent died, budget ran out, session
                      # ended. Records what exists on disk, what is missing, and what the
                      # half-built artifact must NOT be mistaken for. Without this type,
                      # abandoned work is indistinguishable from unexplored work, and the
                      # next wave either re-does it or, worse, trusts it.
]

# Ordered weakest -> strongest. KNOWN is orthogonal: true, but already in the literature.
LEVELS = ["V0", "V1", "V2", "V3", "V4"]
ALL_LEVELS = LEVELS + ["KNOWN"]

LEVEL_MEANING = {
    "V0": "asserted / plausible / unverified",
    "V1": "checked numerically or on small cases",
    "V2": "exhaustively verified over a stated range, or certificate produced",
    "V3": "survived an adversarial refutation pass",
    "V4": "machine-checked in Lean, zero sorries",
    "KNOWN": "true but already in the literature (cited)",
}


def ledger_path(campaign: str) -> str:
    return os.path.join(campaign, "ledger.jsonl")


def level_rank(level: str) -> int:
    """KNOWN sorts alongside V2: solid, but not this campaign's original result."""
    if level == "KNOWN":
        return 2
    return LEVELS.index(level) if level in LEVELS else 0


def add(campaign: str, **fields: Any) -> dict:
    etype = fields.get("type", "CLAIM")
    if etype not in ENTRY_TYPES:
        raise ValueError(f"unknown type {etype!r}; expected one of {ENTRY_TYPES}")
    level = fields.get("level", "V0")
    if level not in ALL_LEVELS:
        raise ValueError(f"unknown level {level!r}; expected one of {ALL_LEVELS}")

    entry = {
        "id": fields.get("id") or uuid.uuid4().hex[:8],
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "type": etype,
        "author": fields.get("author", "unknown"),
        "statement": fields.get("statement", ""),
        "evidence": fields.get("evidence", ""),
        "level": level,
        "refs": fields.get("refs") or [],
        "status": fields.get("status", "open"),
        "parent": fields.get("parent"),
        "artifacts": fields.get("artifacts") or [],
    }
    os.makedirs(campaign, exist_ok=True)
    with open(ledger_path(campaign), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def _raw(campaign: str) -> list[dict]:
    path = ledger_path(campaign)
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass  # a torn concurrent write; skip rather than fail the campaign
    return out


def load(campaign: str) -> list[dict]:
    """Fold update records onto the entries they reference."""
    entries: dict[str, dict] = {}
    order: list[str] = []
    for rec in _raw(campaign):
        if rec.get("type") == "_UPDATE":
            target = entries.get(rec.get("target", ""))
            if target:
                for k in ("level", "status", "evidence"):
                    if rec.get(k):
                        target[k] = rec[k]
                if rec.get("note"):
                    target.setdefault("notes", []).append(rec["note"])
            continue
        eid = rec["id"]
        if eid not in entries:
            order.append(eid)
        entries[eid] = rec
    return [entries[i] for i in order]


def update(campaign: str, entry_id: str, **fields: Any) -> dict:
    rec = {
        "type": "_UPDATE",
        "id": uuid.uuid4().hex[:8],
        "target": entry_id,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        **{k: v for k, v in fields.items() if v is not None},
    }
    with open(ledger_path(campaign), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def query(campaign: str, types=None, min_level=None, status=None) -> list[dict]:
    out = load(campaign)
    if types:
        want = {t.upper() for t in types}
        out = [e for e in out if e["type"] in want]
    if min_level:
        floor = level_rank(min_level)
        out = [e for e in out if level_rank(e["level"]) >= floor]
    if status:
        out = [e for e in out if e.get("status") == status]
    return out


def _fmt(e: dict) -> str:
    head = f"[{e['id']}] {e['type']} ({e['level']}) — {e['author']}"
    lines = [head, f"  {e['statement']}"]
    if e.get("evidence"):
        lines.append(f"  evidence: {e['evidence']}")
    if e.get("refs"):
        lines.append(f"  refs: {', '.join(e['refs'])}")
    if e.get("artifacts"):
        lines.append(f"  artifacts: {', '.join(e['artifacts'])}")
    for n in e.get("notes", []):
        lines.append(f"  note: {n}")
    return "\n".join(lines)


def brief(campaign: str) -> str:
    """The context block handed to every spawned agent."""
    entries = load(campaign)
    if not entries:
        return "## Ledger\n(empty — this is the first wave)\n"

    def section(title: str, items: list[dict], empty: str) -> str:
        if not items:
            return f"## {title}\n{empty}\n"
        return f"## {title}\n" + "\n".join(_fmt(e) for e in items) + "\n"

    dead = [e for e in entries if e["type"] in ("DEADEND", "BARRIER")]
    solid = [
        e for e in entries
        if e["type"] in ("LEMMA", "CONSTRUCTION", "CLAIM") and level_rank(e["level"]) >= 1
    ]
    threads = [e for e in entries if e["type"] == "OPEN_THREAD" and e.get("status") == "open"]
    refs = [e for e in entries if e["type"] == "REFERENCE"]
    questions = [e for e in entries if e["type"] == "QUESTION" and e.get("status") == "open"]
    unfinished = [e for e in entries if e["type"] == "UNFINISHED" and e.get("status") == "open"]

    parts = [
        section(
            "Already ruled out — do not spend budget here without defeating the stated reason",
            dead,
            "(nothing ruled out yet)",
        ),
        section("Established so far (V1+)", solid, "(nothing above V0 yet)"),
        section(
            "Half-built work — exists on disk but is INCOMPLETE; read before writing anything "
            "near it, and do not mistake it for either finished work or an unexplored direction",
            unfinished,
            "(none recorded)",
        ),
        section("Open threads", threads, "(none recorded)"),
        section("Open questions", questions, "(none recorded)"),
        section("References retrieved", refs, "(none yet — the Scout has not run)"),
    ]
    return "\n".join(parts)


def audit(campaign: str) -> dict:
    """The phase-close gate: what this campaign owes before it may advance.

    A campaign does not fail by being wrong. It fails by moving on while something is
    unchecked, half-built, or asserted — and then forgetting which was which. Each list
    below is a specific way that happens, taken from campaigns where it did.
    """
    entries = load(campaign)
    # "deferred" is a first-class outcome, distinct from "closed" and from "forgotten":
    # the item is still owed, but someone wrote down why it is being carried. A gate that
    # cannot tell a reasoned deferral from an oversight cries wolf on every run and stops
    # being read, which is the failure mode this whole file exists to avoid.
    open_ = lambda e: e.get("status") not in ("closed", "deferred")
    deferred = [e for e in entries if e.get("status") == "deferred"]

    unrefuted = [
        e for e in entries
        if e["type"] == "CLAIM" and e["level"] in ("V0", "V1", "V2") and open_(e)
    ]
    unfinished = [e for e in entries if e["type"] == "UNFINISHED" and open_(e)]
    # A DEADEND reached by refutation is itself a claim. Phase 1 of the ex(n;C4) campaign
    # lost a whole direction to a "counterexample" that was a computational error, so a
    # refutation that nobody re-verified is tracked as debt, exactly like an unrefuted claim.
    soft_deadends = [
        e for e in entries
        if e["type"] == "DEADEND" and level_rank(e["level"]) < 2 and open_(e)
    ]
    no_evidence = [e for e in entries if not e.get("evidence") and e["level"] != "V0"]

    debts = {
        "claims_never_refuted": unrefuted,
        "unfinished_work": unfinished,
        "refutations_not_independently_checked": soft_deadends,
        "graded_above_V0_without_stated_evidence": no_evidence,
    }
    total = sum(len(v) for v in debts.values())
    return {
        "clean": total == 0,
        "total_debt": total,
        "debts": {k: [f"[{e['id']}] {e['statement'][:110]}" for e in v] for k, v in debts.items()},
        "deferred_with_reason": [
            f"[{e['id']}] {e['statement'][:90]}"
            + ("  <- NO REASON RECORDED, treat as debt" if not e.get("notes") else "")
            for e in deferred
        ],
        "verdict": (
            "CLEAN — this phase may close."
            if total == 0 else
            f"{total} item(s) outstanding. Do not close the phase, do not report a final "
            "table, and do not send anything outward until each is resolved or explicitly "
            "deferred in writing with a reason (ledger.py update --status deferred --note ...)."
        ),
    }


def stats(campaign: str) -> dict:
    """KNOWN is reported separately from the V-scale on purpose.

    KNOWN means 'true, but someone else proved it' — folding it into the V-ladder makes
    a campaign that only did a literature sweep look like it produced a V2 original
    result, which is precisely the overclaim this ledger exists to prevent.
    """
    entries = load(campaign)
    by_type: dict[str, int] = {}
    by_level: dict[str, int] = {}
    for e in entries:
        by_type[e["type"]] = by_type.get(e["type"], 0) + 1
        by_level[e["level"]] = by_level.get(e["level"], 0) + 1

    originals = [e for e in entries if e["level"] in LEVELS]
    best = max((LEVELS.index(e["level"]) for e in originals), default=-1)
    known_count = by_level.get("KNOWN", 0)
    return {
        "entries": len(entries),
        "by_type": by_type,
        "by_level": by_level,
        "highest_original_evidence": LEVELS[best] if best >= 0 else "none",
        "known_results_recorded": known_count,
        "note": (
            f"{known_count} finding(s) are KNOWN — already in the literature, not this "
            "campaign's result. Report them with citations, never as original."
            if known_count else
            "No literature results recorded yet — has the Scout run?"
        ),
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="append an entry")
    a.add_argument("--campaign", required=True)
    a.add_argument("--type", required=True, choices=ENTRY_TYPES)
    a.add_argument("--author", default="unknown")
    a.add_argument("--statement", required=True)
    a.add_argument("--evidence", default="")
    a.add_argument("--level", default="V0", choices=ALL_LEVELS)
    a.add_argument("--refs", default="", help="comma-separated")
    a.add_argument("--artifacts", default="", help="comma-separated paths")
    a.add_argument("--parent", default=None)
    a.add_argument("--status", default="open")

    l = sub.add_parser("list", help="list entries")
    l.add_argument("--campaign", required=True)
    l.add_argument("--type", action="append", dest="types")
    l.add_argument("--min-level", default=None, choices=ALL_LEVELS)
    l.add_argument("--status", default=None)
    l.add_argument("--json", action="store_true")

    b = sub.add_parser("brief", help="print the agent context block")
    b.add_argument("--campaign", required=True)

    u = sub.add_parser("update", help="change level/status of an entry")
    u.add_argument("--campaign", required=True)
    u.add_argument("--id", required=True)
    u.add_argument("--level", default=None, choices=ALL_LEVELS)
    # --status takes any string; "closed" and "deferred" are the two the audit understands.
    u.add_argument("--status", default=None)
    u.add_argument("--evidence", default=None)
    u.add_argument("--note", default=None)

    ad = sub.add_parser("audit", help="phase-close gate: list what the campaign still owes")
    ad.add_argument("--campaign", required=True)

    s = sub.add_parser("stats", help="campaign summary")
    s.add_argument("--campaign", required=True)

    args = p.parse_args()

    if args.cmd == "add":
        e = add(
            args.campaign,
            type=args.type,
            author=args.author,
            statement=args.statement,
            evidence=args.evidence,
            level=args.level,
            refs=[r.strip() for r in args.refs.split(",") if r.strip()],
            artifacts=[r.strip() for r in args.artifacts.split(",") if r.strip()],
            parent=args.parent,
            status=args.status,
        )
        print(f"added {e['id']} ({e['type']}, {e['level']})")
    elif args.cmd == "list":
        rows = query(args.campaign, args.types, args.min_level, args.status)
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        elif not rows:
            print("(no matching entries)")
        else:
            print("\n\n".join(_fmt(e) for e in rows))
    elif args.cmd == "brief":
        print(brief(args.campaign))
    elif args.cmd == "update":
        update(args.campaign, args.id, level=args.level, status=args.status,
               evidence=args.evidence, note=args.note)
        print(f"updated {args.id}")
    elif args.cmd == "audit":
        rep = audit(args.campaign)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if rep["clean"] else 2
    elif args.cmd == "stats":
        print(json.dumps(stats(args.campaign), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
