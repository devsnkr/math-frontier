#!/usr/bin/env python3
"""MCP server: the shared research ledger.

This is the piece that makes a set of agents into a team. Every agent reads the ledger
before starting and appends to it when it finishes, so a dead end found by one agent
stops the other eight from re-walking it — which is the single largest source of wasted
budget in multi-agent research.

Register (per-project or user scope):
    See references/mcp-setup.md for Claude Code and Codex.

Set MATH_CAMPAIGN to a campaign directory to make the `campaign` argument optional.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import ledger  # noqa: E402
from mcp_common import Server  # noqa: E402

server = Server("math-ledger")


def _campaign(campaign: str | None) -> str:
    c = campaign or os.environ.get("MATH_CAMPAIGN")
    if not c:
        raise ValueError("no campaign directory given and MATH_CAMPAIGN is unset")
    return os.path.abspath(os.path.expanduser(c))


@server.tool(
    "ledger_add",
    "Record a finding in the campaign's research ledger. Use this at the end of every "
    "piece of work — including failures. DEADEND entries are as valuable as results: "
    "they stop other agents repeating the attempt. Never record above the evidence level "
    "you actually reached.",
    {
        "type": "object",
        "properties": {
            "type": {
                "type": "string",
                "enum": ledger.ENTRY_TYPES,
                "description": "LEMMA/CLAIM/CONSTRUCTION/DEADEND/BARRIER/REFERENCE/OPEN_THREAD/QUESTION/DATA",
            },
            "statement": {"type": "string", "description": "The finding, stated precisely."},
            "author": {"type": "string", "description": "Your agent role, e.g. 'refuter'."},
            "evidence": {"type": "string", "description": "How you know. For DEADEND: why it died."},
            "level": {
                "type": "string",
                "enum": ledger.ALL_LEVELS,
                "description": "V0 unverified | V1 numeric | V2 exhaustive/certificate | "
                               "V3 survived refutation | V4 Lean-checked | KNOWN in literature",
            },
            "refs": {"type": "array", "items": {"type": "string"},
                     "description": "Real, retrieved citations only (arXiv IDs, DOIs)."},
            "artifacts": {"type": "array", "items": {"type": "string"},
                          "description": "Paths to scripts, proofs, data files."},
            "campaign": {"type": "string", "description": "Campaign directory (defaults to $MATH_CAMPAIGN)."},
        },
        "required": ["type", "statement"],
    },
)
def ledger_add(type, statement, author="agent", evidence="", level="V0",
               refs=None, artifacts=None, campaign=None):
    e = ledger.add(_campaign(campaign), type=type, statement=statement, author=author,
                   evidence=evidence, level=level, refs=refs or [], artifacts=artifacts or [])
    return f"recorded {e['id']} — {e['type']} at {e['level']} ({ledger.LEVEL_MEANING[e['level']]})"


@server.tool(
    "ledger_brief",
    "Read the campaign state before starting work: what is ruled out, what is established, "
    "what threads are open. Call this FIRST, every time — working without it means "
    "rediscovering someone else's dead end.",
    {
        "type": "object",
        "properties": {"campaign": {"type": "string"}},
    },
)
def ledger_brief(campaign=None):
    return ledger.brief(_campaign(campaign))


@server.tool(
    "ledger_query",
    "Filter ledger entries by type, minimum evidence level, or status.",
    {
        "type": "object",
        "properties": {
            "types": {"type": "array", "items": {"type": "string", "enum": ledger.ENTRY_TYPES}},
            "min_level": {"type": "string", "enum": ledger.ALL_LEVELS},
            "status": {"type": "string", "enum": ["open", "closed", "refuted"]},
            "campaign": {"type": "string"},
        },
    },
)
def ledger_query(types=None, min_level=None, status=None, campaign=None):
    rows = ledger.query(_campaign(campaign), types, min_level, status)
    return rows or "(no matching entries)"


@server.tool(
    "ledger_update",
    "Change an entry's evidence level or status — e.g. the Refuter promoting a claim to V3 "
    "after a failed attack, or demoting it after a successful one.",
    {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "level": {"type": "string", "enum": ledger.ALL_LEVELS},
            "status": {"type": "string", "enum": ["open", "closed", "refuted"]},
            "note": {"type": "string"},
            "campaign": {"type": "string"},
        },
        "required": ["id"],
    },
)
def ledger_update(id, level=None, status=None, note=None, campaign=None):
    ledger.update(_campaign(campaign), id, level=level, status=status, note=note)
    return f"updated {id}"


@server.tool(
    "ledger_stats",
    "Campaign summary: entry counts by type and evidence level, and the highest level reached. "
    "Use before writing the report to see honestly what the campaign actually established.",
    {"type": "object", "properties": {"campaign": {"type": "string"}}},
)
def ledger_stats(campaign=None):
    return ledger.stats(_campaign(campaign))


if __name__ == "__main__":
    server.run()
