#!/usr/bin/env bash
# Check for / install the verification backends used by math-frontier.
#
#   setup_verifiers.sh --check          report what is available (default)
#   setup_verifiers.sh --install-lean   elan + a lake project with mathlib (several GB, slow)
#   setup_verifiers.sh --install-sage   SageMath via Homebrew/apt (very large)
#   setup_verifiers.sh --install-pari   PARI/GP (small, fast, high value for number theory)
#   setup_verifiers.sh --install-python extra Python libs (mpmath, networkx, python-sat)
#
# Nothing installs without an explicit flag. Missing tools cap the evidence levels a
# campaign can reach — that is a reason to report a lower level, never a reason to
# assert an unverified result.

set -uo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LEAN_PROJECT="${MATH_LEAN_PROJECT:-$HOME/math-frontier-lean}"

green() { printf '\033[32m%s\033[0m\n' "$1"; }
red()   { printf '\033[31m%s\033[0m\n' "$1"; }
dim()   { printf '\033[2m%s\033[0m\n' "$1"; }

have() { command -v "$1" >/dev/null 2>&1; }

report() {
  local name="$1" cmd="$2" why="$3"
  if have "$cmd"; then
    green "  ✓ $name  ($(command -v "$cmd"))"
  else
    red   "  ✗ $name  — $why"
  fi
}

do_check() {
  echo "Verification backends:"
  echo
  echo "Tier 0 — always required:"
  report "python3" python3 "install python3"
  for lib in sympy numpy mpmath; do
    if python3 -c "import $lib" 2>/dev/null; then
      green "  ✓ $lib ($(python3 -c "import $lib;print($lib.__version__)" 2>/dev/null))"
    else
      red "  ✗ $lib — pip install $lib"
    fi
  done
  echo
  echo "Tier 1 — formal proof (unlocks evidence level V4):"
  report "lean" lean "run: $0 --install-lean"
  report "lake" lake "run: $0 --install-lean"
  if [ -d "$LEAN_PROJECT" ]; then
    green "  ✓ lean project at $LEAN_PROJECT"
  else
    red "  ✗ no mathlib project — run: $0 --install-lean"
  fi
  echo
  echo "Tier 2 — computational algebra / number theory:"
  report "SageMath" sage "run: $0 --install-sage"
  report "PARI/GP" gp "run: $0 --install-pari"
  echo
  echo "Optional Python:"
  for lib in networkx pysat; do
    if python3 -c "import $lib" 2>/dev/null; then
      green "  ✓ $lib"
    else
      dim   "  · $lib — run: $0 --install-python"
    fi
  done
  echo
  echo "Reachable evidence levels with what is installed:"
  local levels="V0, V1, V2, V3"
  if have lake && [ -d "$LEAN_PROJECT" ]; then levels="$levels, V4"; fi
  echo "  $levels"
  if ! have lake || [ ! -d "$LEAN_PROJECT" ]; then
    dim "  (V4 needs Lean + mathlib. V3 needs no tooling — it is an adversarial review pass.)"
  fi
}

install_python() {
  echo "Installing optional Python libraries…"
  python3 -m pip install --user --upgrade mpmath networkx python-sat || {
    red "pip install failed — try: python3 -m pip install --break-system-packages --user mpmath networkx python-sat"
    return 1
  }
  green "done"
}

install_pari() {
  if have gp; then green "PARI/GP already installed"; return 0; fi
  if have brew; then brew install pari
  elif have apt-get; then sudo apt-get update && sudo apt-get install -y pari-gp
  else red "install PARI/GP manually: https://pari.math.u-bordeaux.fr/"; return 1; fi
}

install_sage() {
  if have sage; then green "SageMath already installed"; return 0; fi
  echo "SageMath is a multi-GB install and takes a while."
  if have brew; then brew install --cask sage
  elif have apt-get; then sudo apt-get update && sudo apt-get install -y sagemath
  else red "see https://doc.sagemath.org/html/en/installation/"; return 1; fi
}

install_lean() {
  if ! have elan; then
    echo "Installing elan (Lean toolchain manager)…"
    curl -fsSL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -o /tmp/elan-init.sh || {
      red "download failed"; return 1; }
    sh /tmp/elan-init.sh -y || { red "elan install failed"; return 1; }
    export PATH="$HOME/.elan/bin:$PATH"
  fi
  if [ -d "$LEAN_PROJECT" ]; then
    green "Lean project already at $LEAN_PROJECT"
  else
    echo "Creating a mathlib project at $LEAN_PROJECT — the first build downloads several GB"
    echo "and takes 10-30 minutes. Leave it running."
    mkdir -p "$(dirname "$LEAN_PROJECT")"
    ( cd "$(dirname "$LEAN_PROJECT")" && \
      "$HOME/.elan/bin/lake" +leanprover-community/mathlib4:lean-toolchain new "$(basename "$LEAN_PROJECT")" math ) || {
        red "lake new failed"; return 1; }
  fi
  ( cd "$LEAN_PROJECT" && lake exe cache get && lake build ) || {
    red "mathlib build failed — try 'cd $LEAN_PROJECT && lake exe cache get && lake build' by hand"; return 1; }
  green "Lean + mathlib ready at $LEAN_PROJECT"
  echo
  echo "Add this to your shell profile so the verify MCP server can find it:"
  echo "  export MATH_LEAN_PROJECT=\"$LEAN_PROJECT\""
  echo "  export PATH=\"\$HOME/.elan/bin:\$PATH\""
}

case "${1:---check}" in
  --check)          do_check ;;
  --install-lean)   install_lean ;;
  --install-sage)   install_sage ;;
  --install-pari)   install_pari ;;
  --install-python) install_python ;;
  --install-all)    install_python; install_pari; install_lean; install_sage ;;
  *) echo "usage: $0 [--check|--install-lean|--install-sage|--install-pari|--install-python|--install-all]"; exit 2 ;;
esac
