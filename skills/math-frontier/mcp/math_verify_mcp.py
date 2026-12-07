#!/usr/bin/env python3
"""MCP server: verification dispatch.

The verifier is the whole game — every AI result on a real open problem had a cheap,
automatic, machine-checkable scorer behind it, and every failure had an agent reasoning
fluently with nothing checking it. This server is where a claim gets turned into a
number, a certificate, or a kernel-checked proof.

Tools degrade gracefully: sympy/numeric checks always work; Lean and Sage report that
they are missing rather than pretending to have run.

Register:
    See references/mcp-setup.md for Claude Code and Codex.

Sandboxing note: `check_python` executes the code you give it in a subprocess with a
timeout. It runs with your user's permissions — it is a calculator for your own campaign
scripts, not a sandbox for untrusted code.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp_common import Server  # noqa: E402

server = Server("math-verify")
VERIFIER_SETUP = shlex.quote(str(Path(__file__).resolve().parents[1] / "scripts" / "setup_verifiers.sh"))


def _run(cmd: list[str], timeout: int, cwd: str | None = None, inp: str | None = None) -> dict:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           cwd=cwd, input=inp)
        return {"ok": p.returncode == 0, "returncode": p.returncode,
                "stdout": p.stdout[-8000:], "stderr": p.stderr[-4000:]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "returncode": None, "stdout": "", "stderr": f"timed out after {timeout}s"}
    except FileNotFoundError as exc:
        return {"ok": False, "returncode": None, "stdout": "", "stderr": f"not installed: {exc}"}


@server.tool(
    "check_python",
    "Run a Python verification script (sympy and numpy available) and return its output. "
    "Use for exhaustive small-case checks, counterexample searches, and symbolic identity "
    "verification. Make the script PRINT its verdict explicitly and state the exact range "
    "it covered — 'verified for n <= 34' is a result, 'verified for small n' is not.",
    {
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "Python source. Print results; exit nonzero to signal failure."},
            "timeout": {"type": "integer", "default": 60, "maximum": 600},
        },
        "required": ["code"],
    },
)
def check_python(code, timeout=60):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as fh:
        fh.write(code)
        path = fh.name
    try:
        return _run([sys.executable, path], min(int(timeout), 600))
    finally:
        os.unlink(path)


@server.tool(
    "sympy_identity",
    "Check whether two symbolic expressions are equal, via simplify(lhs - rhs). Returns "
    "PROVEN_EQUAL, PROVEN_UNEQUAL, or INCONCLUSIVE. Treat INCONCLUSIVE as inconclusive — "
    "sympy failing to simplify is not evidence of inequality.",
    {
        "type": "object",
        "properties": {
            "lhs": {"type": "string"},
            "rhs": {"type": "string"},
            "symbols": {"type": "string", "description": "Space-separated symbol names, e.g. 'n k x'."},
            "assumptions": {"type": "string",
                            "description": "Optional, e.g. 'positive=True, integer=True'."},
        },
        "required": ["lhs", "rhs", "symbols"],
    },
)
def sympy_identity(lhs, rhs, symbols, assumptions=""):
    code = f"""
import sympy as sp
{symbols.replace(' ', ', ')} = sp.symbols({symbols!r}{', ' + assumptions if assumptions else ''})
lhs = sp.sympify({lhs!r}); rhs = sp.sympify({rhs!r})
d = sp.simplify(sp.expand(lhs - rhs))
if d == 0:
    print("PROVEN_EQUAL")
else:
    n = sp.nsimplify(d)
    print("INCONCLUSIVE" if n.free_symbols else ("PROVEN_EQUAL" if n == 0 else "PROVEN_UNEQUAL"))
    print("difference:", d)
"""
    return _run([sys.executable, "-c", code], 120)


@server.tool(
    "lean_check",
    "Type-check Lean 4 code against mathlib. This is the only route to evidence level V4. "
    "Report the sorry count honestly — a file with sorries is a partial result, and a file "
    "that does not compile is not a result at all. Remember the kernel certifies that you "
    "proved the statement you WROTE, so have a human read the statement.",
    {
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "Lean 4 source, including imports."},
            "project_dir": {"type": "string",
                            "description": "Lake project with mathlib as a dependency. Defaults to $MATH_LEAN_PROJECT."},
            "timeout": {"type": "integer", "default": 300, "maximum": 1800},
        },
        "required": ["code"],
    },
)
def lean_check(code, project_dir=None, timeout=300):
    if shutil.which("lake") is None:
        return ("Lean is not installed. Run:\n"
                f"  bash {VERIFIER_SETUP} --install-lean\n"
                "Do NOT record a V4 claim without a clean build — say the tool was unavailable.")
    proj = project_dir or os.environ.get("MATH_LEAN_PROJECT")
    if not proj or not os.path.isdir(proj):
        return ("No Lean project with mathlib available. Create one with "
                "setup_verifiers.sh --install-lean, or pass project_dir.")
    src = os.path.join(proj, "Scratch.lean")
    with open(src, "w", encoding="utf-8") as fh:
        fh.write(code)
    res = _run(["lake", "env", "lean", "Scratch.lean"], min(int(timeout), 1800), cwd=proj)
    sorries = code.count("sorry")
    res["sorry_count"] = sorries
    res["verdict"] = (
        "V4_ELIGIBLE — compiles clean with no sorries" if res["ok"] and sorries == 0
        else f"PARTIAL — compiles with {sorries} sorries" if res["ok"]
        else "FAILED — does not compile"
    )
    return res


@server.tool(
    "sage_eval",
    "Evaluate SageMath code. Use for number theory that sympy cannot do well: elliptic "
    "curve ranks, Sha, modular forms, L-functions, algebraic number fields, lattices.",
    {
        "type": "object",
        "properties": {
            "code": {"type": "string"},
            "timeout": {"type": "integer", "default": 120, "maximum": 900},
        },
        "required": ["code"],
    },
)
def sage_eval(code, timeout=120):
    exe = shutil.which("sage")
    if exe is None:
        return ("SageMath is not installed. Run:\n"
                f"  bash {VERIFIER_SETUP} --install-sage\n"
                "Meanwhile, sympy covers basic number theory; do not fake the answer.")
    with tempfile.NamedTemporaryFile("w", suffix=".sage", delete=False, encoding="utf-8") as fh:
        fh.write(code)
        path = fh.name
    try:
        return _run([exe, path], min(int(timeout), 900))
    finally:
        os.unlink(path)


@server.tool(
    "pari_eval",
    "Evaluate PARI/GP code. Fast and precise for number theory: zeta zeros, class numbers, "
    "factorization, elliptic curves, high-precision arithmetic.",
    {
        "type": "object",
        "properties": {
            "code": {"type": "string"},
            "timeout": {"type": "integer", "default": 120, "maximum": 900},
        },
        "required": ["code"],
    },
)
def pari_eval(code, timeout=120):
    exe = shutil.which("gp")
    if exe is None:
        return ("PARI/GP is not installed. Run:\n"
                f"  bash {VERIFIER_SETUP} --install-pari")
    return _run([exe, "-q"], min(int(timeout), 900), inp=code + "\nquit\n")


@server.tool(
    "verifier_status",
    "Report which verification backends are available, and therefore which evidence "
    "levels this campaign can actually reach. Call this before promising anything.",
    {"type": "object", "properties": {}},
)
def verifier_status():
    have = {
        "python3": sys.executable,
        "sympy": _run([sys.executable, "-c", "import sympy;print(sympy.__version__)"], 30)["stdout"].strip() or None,
        "numpy": _run([sys.executable, "-c", "import numpy;print(numpy.__version__)"], 30)["stdout"].strip() or None,
        "mpmath": _run([sys.executable, "-c", "import mpmath;print(mpmath.__version__)"], 30)["stdout"].strip() or None,
        "lean": shutil.which("lean"),
        "lake": shutil.which("lake"),
        "sage": shutil.which("sage"),
        "pari_gp": shutil.which("gp"),
        "lean_project": os.environ.get("MATH_LEAN_PROJECT"),
    }
    # V3 is in the list unconditionally: it is an adversarial review pass, not a tool.
    reachable = ["V0", "V1", "V2", "V3"]
    if have["lake"] and have["lean_project"]:
        reachable.append("V4")
    return {
        "available": have,
        "evidence_levels_reachable": reachable,
        "note": ("V3 needs no tooling — it is an adversarial Refuter pass. "
                 "V4 needs Lean + a mathlib project. Missing tools are a reason to report a "
                 "lower level, never a reason to assert an unverified one."),
    }


if __name__ == "__main__":
    server.run()
