#!/usr/bin/env python3
"""Scaffold a math-frontier campaign directory.

    new_campaign.py "Kissing number in dimension 11" [--dir ~/math-campaigns]

Creates <dir>/<slug>/ with PROBLEM.md (a template you must fill in before spawning
agents), an empty ledger, and workspace subdirectories.
"""

from __future__ import annotations

import argparse
import os
import re
import shlex
import sys
from pathlib import Path

PROBLEM_TEMPLATE = """# {name}

> Fill this in BEFORE spawning any agent. A vague statement here is the single largest
> source of wasted campaign budget, and models are poor at fixing it later — decomposing
> a hard problem into the right pieces is the part they are worst at.

## Precise statement

<Every quantifier explicit. Every constant named. State the ambient objects, the
hypotheses, and the conclusion separately.>

## Success criterion for THIS campaign

<One concrete, checkable outcome. Not "make progress on X". Examples:
 - improve the lower bound for n=11 beyond 593
 - decide the k=4 case
 - produce a Lean proof of Lemma 2.3 with zero sorries
 - determine whether this problem was already solved in the literature>

## Verifier

<One sentence: how would a candidate result be checked? If you cannot answer this,
the campaign is not ready to run. Name the tool: sympy script / exhaustive search over
range R / Lean kernel / SAT certificate / interval arithmetic.>

## What would falsify a claimed result

<The concrete test that would show a claimed answer is wrong.>

## Known status at campaign start

<Best known result, source, year — leave blank; the Scout fills this in first.>

## Ladder rung

<L0 literature | L1 pattern discovery | L2 construction | L3 sub-proof | L4 formalization
 | L5 full problem (expect failure; run as a structured refutation)>
"""

REPORT_STUB = """# Кампания: {name}

*(Отчёт пишет агент Referee в конце кампании. Пока пусто.)*

## Что установлено
## Что опровергнуто
## Барьеры
## Открытые нити
## Верификация
## Литература
"""


HANDOFF_STUB = """# {name} — состояние кампании и план работ

**Обновлено:** (дата последней сессии)

Этот файл — **точка входа**. Прочитав его, можно продолжить работу, не поднимая
переписку предыдущих сессий. Он отвечает на четыре вопроса и ни на какие другие.
Подробности живут в `ledger.jsonl`, отчёт — в `REPORT.md`.

Держи его коротким. Файл, который перестали обновлять, хуже, чем его отсутствие,
потому что ему верят.

---

## 1. Задача

(одно-два предложения; точная формулировка — в `PROBLEM.md`)

## 2. Что установлено

(таблица или список с уровнями V0-V4/KNOWN. Ничего выше реально достигнутого.)

## 3. Что не получилось — не повторять

(каждый тупик с ПРИЧИНОЙ. Это самая полезная секция файла: она экономит
следующей сессии дни. Сюда же — что оказалось наполовину построенным и где.)

## 3a. Не объяснено

(реестр: наблюдение [уровень, N] — что уже исключено (с решающим числом) — следующий проверимый шаг.
Без третьего поля запись не вносится; две попытки без продвижения — «отложено» с причиной.
Процедура — references/explaining.md.)

## 4. Куда идём дальше

(пронумерованные шаги. У блокирующего шага должно быть написано, чем он блокирует.)

---

## Команды

```bash
L={ledger_path}
python3 "$L" brief  --campaign .    # контекст для спавна агента
python3 "$L" audit  --campaign .    # что кампания задолжала; ненулевой код = фазу не закрывать
python3 "$L" list   --campaign . --min-level V3
```
"""


def slugify(name: str) -> str:
    s = name.lower()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r"[\s_]+", "-", s).strip("-")
    return s[:60] or "campaign"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name", help="problem name")
    p.add_argument("--dir", default="./campaigns", help="parent directory (default ./campaigns)")
    p.add_argument("--slug", default=None)
    args = p.parse_args()

    slug = args.slug or slugify(args.name)
    root = os.path.abspath(os.path.expanduser(os.path.join(args.dir, slug)))
    if os.path.exists(root) and os.listdir(root):
        print(f"campaign already exists: {root}", file=sys.stderr)
        print("(re-run with --slug to make a fresh one)", file=sys.stderr)
        return 1

    for sub in ("workspace", "workspace/proofs", "workspace/scripts", "workspace/data", "workspace/lean"):
        os.makedirs(os.path.join(root, sub), exist_ok=True)

    with open(os.path.join(root, "PROBLEM.md"), "w", encoding="utf-8") as fh:
        fh.write(PROBLEM_TEMPLATE.format(name=args.name))
    with open(os.path.join(root, "REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write(REPORT_STUB.format(name=args.name))
    # HANDOFF.md is the entry point for the NEXT session. REPORT.md reports outward;
    # HANDOFF.md resumes inward. Campaigns span many sessions and the two jobs are
    # different, so they are different files.
    scripts_dir = Path(__file__).resolve().parent
    with open(os.path.join(root, "HANDOFF.md"), "w", encoding="utf-8") as fh:
        ledger_path = shlex.quote(str(scripts_dir / "ledger.py"))
        fh.write(HANDOFF_STUB.format(name=args.name, ledger_path=ledger_path))
    open(os.path.join(root, "ledger.jsonl"), "a", encoding="utf-8").close()

    print(f"campaign created: {root}")
    print("\nnext:")
    print(f"  1. fill in {os.path.join(root, 'PROBLEM.md')} — especially the Verifier line")
    verifier_path = shlex.quote(str(scripts_dir / "setup_verifiers.sh"))
    print(f"  2. check verifiers:  bash {verifier_path} --check")
    print("  3. spawn Scout + Cartographer (see references/agents.md)")
    print(f"  4. keep {os.path.join(root, 'HANDOFF.md')} current — it is how the next session resumes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
