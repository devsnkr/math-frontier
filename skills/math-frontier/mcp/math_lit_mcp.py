#!/usr/bin/env python3
"""MCP server: mathematical literature search (arXiv, zbMATH, Crossref, OEIS).

Exists to make citations checkable. Every reference an agent records must come from an
actual retrieval through one of these tools — a plausible-looking fabricated citation is
worse than no citation, and it is the failure mode that produced the October 2025
"Erdősgate" retraction.

It is also the highest-expected-value tool in the whole skill: a large share of problems
listed as "open" are open only because the solution sits in an obscure or non-English
paper. Finding that paper is a real result.

Register:
    See references/mcp-setup.md for Claude Code and Codex.

Stdlib only. Set MATH_LIT_MAILTO to your email for Crossref's polite pool (faster, higher
rate limits).
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp_common import Server  # noqa: E402

server = Server("math-lit")

MAILTO = os.environ.get("MATH_LIT_MAILTO", "")
UA = f"math-frontier/0.1 (mailto:{MAILTO})" if MAILTO else "math-frontier/0.1"


def _fetch(url: str, timeout: int = 30, retries: int = 2) -> bytes:
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # 429s are common on these APIs; back off and retry
            last = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"fetch failed for {url}: {last}")


# ---------------------------------------------------------------- arXiv

@server.tool(
    "arxiv_search",
    "Search arXiv. Use several different phrasings — terminology drifts between decades "
    "and communities. Be warned that relevance ranking is weak for mathematical phrases "
    "and routinely buries the right paper: finding nothing here is NOT evidence that "
    "nothing exists. Once you have an author name or exact title from a citation trail, "
    "re-query with a fielded form (ti:\"...\" or au:\"...\"), which is far more reliable.",
    {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search terms, or a fielded query like ti:\"cap set\"."},
            "max_results": {"type": "integer", "default": 10, "maximum": 50},
            "category": {"type": "string", "description": "Optional arXiv category, e.g. math.CO, math.NT, cs.CC."},
            "sort": {"type": "string", "enum": ["relevance", "lastUpdatedDate", "submittedDate"],
                     "default": "relevance"},
        },
        "required": ["query"],
    },
)
def arxiv_search(query, max_results=10, category=None, sort="relevance"):
    q = f"all:{query}" if ":" not in query else query
    if category:
        q = f"({q}) AND cat:{category}"
    url = ("http://export.arxiv.org/api/query?"
           + urllib.parse.urlencode({
               "search_query": q,
               "max_results": min(int(max_results), 50),
               "sortBy": sort,
               "sortOrder": "descending",
           }))
    root = ET.fromstring(_fetch(url))
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for entry in root.findall("a:entry", ns):
        def txt(tag):
            el = entry.find(f"a:{tag}", ns)
            return (el.text or "").strip().replace("\n", " ") if el is not None else ""
        aid = txt("id").rsplit("/", 1)[-1]
        out.append({
            "arxiv_id": aid,
            "title": txt("title"),
            "authors": [a.findtext("a:name", "", ns) for a in entry.findall("a:author", ns)],
            "published": txt("published")[:10],
            "updated": txt("updated")[:10],
            "abstract": txt("summary")[:1200],
            "url": f"https://arxiv.org/abs/{aid}",
        })
    if not out:
        return f"No arXiv results for {query!r}. Try different terminology before concluding anything."
    return out


# ---------------------------------------------------------------- zbMATH

@server.tool(
    "zbmath_search",
    "Search zbMATH Open — the mathematics reviewing database. Covers the pre-arXiv "
    "literature and non-English journals that arXiv misses, which is exactly where "
    "solutions to 'open' problems tend to be buried. Search here before declaring "
    "anything unsolved.",
    {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "max_results": {"type": "integer", "default": 10, "maximum": 30},
        },
        "required": ["query"],
    },
)
def zbmath_search(query, max_results=10):
    url = ("https://api.zbmath.org/v1/document/_search?"
           + urllib.parse.urlencode({
               "search_string": query,
               "results_per_page": min(int(max_results), 30),
               "page": 0,
           }))
    data = json.loads(_fetch(url))
    def dig(obj, *path):
        """zbMATH's fields are inconsistently shaped — nested dicts in some records,
        lists or nulls in others. Walk defensively rather than let one odd record
        abort the whole search."""
        for key in path:
            if isinstance(obj, list):
                obj = obj[0] if obj else None
            if not isinstance(obj, dict):
                return None
            obj = obj.get(key)
        if isinstance(obj, list):
            obj = obj[0] if obj else None
        return obj

    out = []
    for doc in data.get("result", []):
        contributors = doc.get("contributors") or {}
        authors = [a.get("name", "") for a in (contributors.get("authors") or [])]
        links = [l.get("identifier") for l in (doc.get("links") or []) if isinstance(l, dict) and l.get("identifier")]
        out.append({
            "zbmath_id": doc.get("id"),
            "title": dig(doc, "title", "title") or "",
            "authors": authors,
            "year": doc.get("year"),
            "source": dig(doc, "source", "series", "short_title") or dig(doc, "source", "book", "title"),
            "language": dig(doc, "language", "languages"),
            "links": links[:3],
        })
    return out or f"No zbMATH results for {query!r}."


# ---------------------------------------------------------------- Crossref

@server.tool(
    "crossref_search",
    "Search Crossref for published papers by title/topic and resolve DOIs. Good for "
    "confirming that a citation you have actually exists and says what you think.",
    {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "max_results": {"type": "integer", "default": 10, "maximum": 30},
            "doi": {"type": "string", "description": "Look up one DOI directly instead of searching."},
        },
    },
)
def crossref_search(query=None, max_results=10, doi=None):
    if doi:
        data = json.loads(_fetch(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}"))
        m = data.get("message", {})
        return {
            "doi": m.get("DOI"),
            "title": (m.get("title") or [""])[0],
            "authors": [f"{a.get('given','')} {a.get('family','')}".strip()
                        for a in m.get("author", [])],
            "year": (m.get("issued", {}).get("date-parts", [[None]])[0] or [None])[0],
            "container": (m.get("container-title") or [""])[0],
            "url": m.get("URL"),
        }
    if not query:
        raise ValueError("give either query or doi")
    url = ("https://api.crossref.org/works?"
           + urllib.parse.urlencode({
               "query": query,
               "rows": min(int(max_results), 30),
               "select": "title,DOI,issued,author,container-title,URL",
           }))
    data = json.loads(_fetch(url))
    return [
        {
            "doi": it.get("DOI"),
            "title": (it.get("title") or [""])[0],
            "authors": [f"{a.get('given','')} {a.get('family','')}".strip()
                        for a in it.get("author", [])][:6],
            "year": (it.get("issued", {}).get("date-parts", [[None]])[0] or [None])[0],
            "container": (it.get("container-title") or [""])[0],
            "url": it.get("URL"),
        }
        for it in data.get("message", {}).get("items", [])
    ] or f"No Crossref results for {query!r}."


# ---------------------------------------------------------------- OEIS

@server.tool(
    "oeis_lookup",
    "Look up OEIS. Run this FIRST on any problem that produces an integer sequence — for "
    "extremal and enumerative problems it is the highest-yield single query available, "
    "and a hit often answers the whole scouting task at once: exact known range, "
    "references, and who computed them. Accepts plain-language descriptions as well as "
    "terms, so try 'C4-free graph maximum edges' before giving up.",
    {
        "type": "object",
        "properties": {
            "sequence": {"type": "string",
                         "description": "Comma-separated terms ('1,1,2,5,14,42'), an A-number ('id:A006855'), or a plain-language description ('maximum edges C4-free graph')."},
            "max_results": {"type": "integer", "default": 5, "maximum": 15},
        },
        "required": ["sequence"],
    },
)
def oeis_lookup(sequence, max_results=5):
    url = "https://oeis.org/search?" + urllib.parse.urlencode({"q": sequence, "fmt": "json", "start": 0})
    raw = _fetch(url)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return f"OEIS returned a non-JSON response for {sequence!r} (usually means no match)."
    if isinstance(data, dict):
        data = data.get("results") or []
    if not data:
        return (f"No OEIS match for {sequence!r}. That is weak evidence of novelty at best — "
                "sequences with few terms or unusual offsets often miss.")
    out = []
    for item in data[:max_results]:
        num = item.get("number")
        out.append({
            "id": f"A{num:06d}" if isinstance(num, int) else str(num),
            "name": item.get("name", ""),
            "data": (item.get("data") or "")[:300],
            "formula": (item.get("formula") or [])[:3],
            "comment": (item.get("comment") or [])[:2],
            "url": f"https://oeis.org/A{num:06d}" if isinstance(num, int) else "",
        })
    return out


# ---------------------------------------------------------------- combined sweep

@server.tool(
    "literature_sweep",
    "Run the same query across arXiv, zbMATH and Crossref at once, for the Scout's "
    "'has this already been solved?' check. Returns everything found; read the actual "
    "papers before concluding a match — a near-miss statement is the common trap.",
    {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "per_source": {"type": "integer", "default": 6, "maximum": 15},
        },
        "required": ["query"],
    },
)
def literature_sweep(query, per_source=6):
    out = {}
    for name, fn in (("arxiv", arxiv_search), ("zbmath", zbmath_search), ("crossref", crossref_search)):
        try:
            out[name] = fn(query, per_source)
        except Exception as exc:
            out[name] = f"ERROR: {exc}"
    out["_reminder"] = ("Absence of results is NOT evidence of novelty — it is evidence that "
                        "these three sources, with this phrasing, found nothing. Record it that way.")
    return out


if __name__ == "__main__":
    server.run()
