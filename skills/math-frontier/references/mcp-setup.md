# The MCP servers

Three servers ship with this skill. They are plain Python, standard library only, no pip install
required — a skill whose point is to run anywhere shouldn't need a dependency tree.

They are optional: everything they do is also reachable through `scripts/ledger.py` and direct tool
calls. But wiring them up changes the agents' behaviour in a way that matters — a tool that appears in
an agent's tool list gets used, while an instruction to run a CLI command competes with everything else
in the prompt. The ledger server in particular is what turns the roster into a team.

## Install in a local client

Set `MATH_FRONTIER_DIR` to the absolute path of the installed skill directory.

### Claude Code

```bash
claude mcp add math-ledger -- python3 "$MATH_FRONTIER_DIR/mcp/math_ledger_mcp.py"
claude mcp add math-lit    -- python3 "$MATH_FRONTIER_DIR/mcp/math_lit_mcp.py"
claude mcp add math-verify -- python3 "$MATH_FRONTIER_DIR/mcp/math_verify_mcp.py"
```

Add `--scope user` to make them available in every project, or `--scope project` to commit them to
`.mcp.json` for a shared campaign repo.

Environment variables (set them in your shell profile, or pass with `-e KEY=VALUE` when adding):

| Variable | Server | Effect |
|---|---|---|
| `MATH_CAMPAIGN` | ledger | Default campaign directory, so agents can omit the `campaign` argument |
| `MATH_LIT_MAILTO` | lit | Your email → Crossref's polite pool: faster, higher rate limits |
| `MATH_LEAN_PROJECT` | verify | Path to the mathlib project, required for `lean_check` |

Verify they came up:

```bash
claude mcp list
```

### Codex

```bash
codex mcp add math-ledger -- python3 "$MATH_FRONTIER_DIR/mcp/math_ledger_mcp.py"
codex mcp add math-lit    -- python3 "$MATH_FRONTIER_DIR/mcp/math_lit_mcp.py"
codex mcp add math-verify -- python3 "$MATH_FRONTIER_DIR/mcp/math_verify_mcp.py"
codex mcp list
```

In hosted sessions, use these servers only if your host and workspace already provide the
connections. Otherwise, use the CLI and literature-search alternatives below.

---

## math-ledger — the shared blackboard

| Tool | Use |
|---|---|
| `ledger_brief` | Read campaign state. **Every agent calls this first.** |
| `ledger_add` | Record a finding — including dead ends |
| `ledger_query` | Filter by type / evidence level / status |
| `ledger_update` | Promote or demote a claim's level (the Refuter's verdict) |
| `ledger_stats` | Honest summary before writing the report |

This is the mechanism behind "agents advancing each other." Without it, nine agents run in parallel
isolation and five of them independently rediscover the same dead end. With it, the second agent to
consider an approach already knows why the first abandoned it.

Storage is append-only JSONL, so concurrent agents can write without a lock and without clobbering each
other. Level and status changes are appended as update records and folded on read.

## math-lit — citations that resolve

| Tool | Source | Use |
|---|---|---|
| `arxiv_search` | arXiv API | Modern preprints; supports fielded queries and category filters |
| `zbmath_search` | zbMATH Open | Pre-arXiv and non-English literature — where solved "open" problems hide |
| `crossref_search` | Crossref | Resolve and confirm a DOI; confirm a citation actually exists |
| `oeis_lookup` | OEIS | Any integer sequence the problem produces |
| `literature_sweep` | all three | The Scout's one-shot "has this been solved?" check |

**Why this server exists.** Every reference an agent records must come from an actual retrieval. A
fabricated but plausible citation is worse than no citation, and citation fabrication is the failure mode
that produced the October 2025 Erdősgate retraction. The Refuter's citation audit re-checks every
reference through these tools.

**Run `oeis_lookup` on every sequence.** It costs seconds and occasionally ends a campaign in its first
minutes by revealing the problem is a known one in disguise.

**zbMATH quirk:** for many records the API returns
`"zbMATH Open Web Interface contents unavailable due to conflicting licenses"` in place of the title and
authors, while still returning the year, journal, zbMATH ID and DOI. That is enough — take the DOI and
resolve it through `crossref_search`.

**Absence of results is not evidence of novelty.** It is evidence that these sources, with that
phrasing, found nothing. Search several phrasings; terminology drifts between decades and communities,
and the paper that settles a problem often uses none of the words the problem is usually stated in.

## math-verify — turning claims into checks

| Tool | Reaches | Notes |
|---|---|---|
| `check_python` | V1–V2 | Runs a script in a subprocess with a timeout |
| `sympy_identity` | V1 | `PROVEN_EQUAL` / `PROVEN_UNEQUAL` / `INCONCLUSIVE` |
| `lean_check` | V4 | Needs Lean + `MATH_LEAN_PROJECT`; reports sorry count |
| `sage_eval` | V1–V2 | Needs SageMath |
| `pari_eval` | V1–V2 | Needs PARI/GP |
| `verifier_status` | — | What's installed, what levels are reachable |

Missing backends report that they are missing. They never pretend to have run — an agent that gets
"Lean is not installed" will report the claim at V3 instead of inventing a V4.

`check_python` executes code with your user's permissions. It is a calculator for your own campaign
scripts, not a sandbox for untrusted code.

---

## Without the servers

Everything still works:

```bash
python3 "$MATH_FRONTIER_DIR/scripts/ledger.py" brief --campaign "<campaign dir>"
python3 "$MATH_FRONTIER_DIR/scripts/ledger.py" add --campaign "<campaign dir>" --type DEADEND ...
```

For literature, use the host’s search and fetch tools to retrieve from the same sources. The citation
discipline is identical — retrieve before you cite, either way.

## Extending

Adding a tool is a decorator and a JSON schema; see `mcp/mcp_common.py`. Servers worth building next,
roughly in order of value:

- **erdosproblems** — the site has no public API, but scraping the problem list into a local index would
  make the Tier A literature sweep (the highest-yield play in the whole skill) systematic instead of
  ad hoc.
- **lmfdb** — L-functions and modular forms database, has a real API. Directly useful for BSD-adjacent
  and analytic number theory campaigns.
- **mathlib search** — semantic search over mathlib declarations, so the Formalizer stops redefining
  things that already exist.
- **SAT/SMT** — a certificate-returning wrapper around a solver, which would make V2 results routine for
  finite combinatorial claims.
