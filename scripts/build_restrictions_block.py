#!/usr/bin/env python3
"""Monta o bloco de restrições em linguagem natural a partir de data/restricoes.json.

Também exporta `format_rule` e `build_restrictions_block` para reuso por
`run_audit.py` e `chat_audit.py`.

Saída:
  - stdout: bloco pronto para colar em {restrictions_block} no prompt augmented
  - data/restrictions_block.txt: mesmo bloco salvo em disco
"""

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INPUT_PATH = REPO_ROOT / "data" / "restricoes.json"
OUTPUT_PATH = REPO_ROOT / "data" / "restrictions_block.txt"


def format_rule(r: dict) -> str:
    """Formata uma regra como 'ID: regra_nl'.

    Inclui o exemplo de violação quando existir (útil para R7a–R7e).
    """
    rid = r["id"]
    nl = (r.get("regra_nl") or "").strip()
    linha = f"{rid}: {nl}"

    exemplo = r.get("exemplo_violacao")
    if exemplo:
        linha += f" Exemplo de violação: {exemplo}"

    return linha


def build_restrictions_block(regras: list) -> str:
    """Monta o bloco completo de restrições concatenadas por quebra de linha."""
    return "\n".join(format_rule(r) for r in regras)


def main():
    if not INPUT_PATH.exists():
        raise SystemExit(
            f"[ERRO] {INPUT_PATH} não encontrado. Rode scripts/extract_constraints.py antes."
        )

    with open(INPUT_PATH, encoding="utf-8") as f:
        regras = json.load(f)

    if not isinstance(regras, list) or not regras:
        raise SystemExit("[ERRO] restricoes.json vazio ou em formato inesperado.")

    bloco = build_restrictions_block(regras)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(bloco + "\n")

    print(f"[OK] {len(regras)} regras formatadas -> {OUTPUT_PATH}")
    print("-" * 70)
    print(bloco)


if __name__ == "__main__":
    main()
