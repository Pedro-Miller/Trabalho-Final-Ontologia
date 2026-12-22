#!/usr/bin/env python3
"""Gera análise qualitativa em Markdown a partir de results_raw.json, user_stories.json e metrics.json.

Saída: data/results/qualitative_analysis.md
"""

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_PATH = REPO_ROOT / "data" / "results" / "results_raw.json"
STORIES_PATH = REPO_ROOT / "data" / "user_stories.json"
METRICS_PATH = REPO_ROOT / "data" / "results" / "metrics.json"
OUTPUT_PATH = REPO_ROOT / "data" / "results" / "qualitative_analysis.md"


def main():
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    stories = {s["id"]: s for s in json.loads(STORIES_PATH.read_text(encoding="utf-8"))}
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    by_key = {(e["story_id"], e["condition"]): e for e in results}

    def fmt_case(sid: str, cond: str) -> str:
        e = by_key[(sid, cond)]
        s = stories[sid]
        gt = s["ground_truth"]
        p = e.get("parsed") or {}
        return (
            f"- **{sid}** (`{s['categoria']}`, regra esperada `{gt['restricao_violada']}` / "
            f"`{gt['tipo_erro']}` → predito `status={p.get('status')}`, "
            f"`tipo_erro={p.get('tipo_erro')}`, `restricao_violada={p.get('restricao_violada')}`, "
            f"`entidade_faltante={p.get('entidade_faltante')}`)\n"
            f"  - *Justificativa:* \"{p.get('justificativa', '')}\""
        )

    b_m = metrics["conditions"]["baseline"]
    a_m = metrics["conditions"]["augmented"]

    lines = [
        "# Análise Qualitativa dos Erros e Divergências",
        "",
        "Gerado automaticamente por `scripts/analyze_errors.py` a partir de "
        "`data/results/results_raw.json` e `data/results/metrics.json`.",
        "",
        "## Resumo quantitativo de apoio",
        "",
        f"- **Baseline:** `status` = {b_m['status_accuracy']['correct']}/15 "
        f"({b_m['status_accuracy']['rate']*100:.1f}%), "
        f"`acerto estrito` = {b_m['strict_accuracy']['correct']}/15 "
        f"({b_m['strict_accuracy']['rate']*100:.1f}%), "
        f"`tipo_erro` = {b_m['tipo_erro_accuracy']['correct']}/15 "
        f"({b_m['tipo_erro_accuracy']['rate']*100:.1f}%), "
        f"`entidade_faltante` = {b_m['entidade_faltante_accuracy']['correct']}/15 "
        f"({b_m['entidade_faltante_accuracy']['rate']*100:.1f}%).",
        f"- **Augmented:** `status` = {a_m['status_accuracy']['correct']}/15 "
        f"({a_m['status_accuracy']['rate']*100:.1f}%), "
        f"`identificação de restrição` = {a_m['restriction_identification_rate']['correct']}/11 "
        f"({a_m['restriction_identification_rate']['rate']*100:.1f}%), "
        f"`acerto estrito` = {a_m['strict_accuracy']['correct']}/15 "
        f"({a_m['strict_accuracy']['rate']*100:.1f}%), "
        f"`tipo_erro` = {a_m['tipo_erro_accuracy']['correct']}/15 "
        f"({a_m['tipo_erro_accuracy']['rate']*100:.1f}%), "
        f"`entidade_faltante` = {a_m['entidade_faltante_accuracy']['correct']}/15 "
        f"({a_m['entidade_faltante_accuracy']['rate']*100:.1f}%).",
        "",
        "---",
        "",
        "## Padrões de falha no cenário Baseline (11 violações)",
        "",
        "### 1. Cardinalidades mínimas e máximas tratadas como opcionais (US-05 a US-09, US-11)",
        "",
        "Sem as cardinalidades explícitas do ReqON, o baseline aceita histórias que omitem "
        "participantes obrigatórios (`US-05`–`US-08`, cardinalidade mínima ≥ 1) ou violam "
        "limites superiores (`US-09`: `describes` exige exatamente 1; `US-11`: um "
        "`Requirement Artifact` pertence a no máximo 1 `Requirement Document`).",
        "",
    ]
    for sid in ("US-05", "US-06", "US-07", "US-08", "US-09", "US-11"):
        lines.append(fmt_case(sid, "baseline"))

    lines.extend([
        "",
        "### 2. Conhecimento geral contradiz axioma específico do ReqON (US-12)",
        "",
        "Em conhecimento geral de Engenharia de Requisitos, um documento é frequentemente "
        "considerado um tipo de item de informação. No ReqON, porém, `Document` e "
        "`Information Item` são subclasses **disjuntas** sob `:nature {disjoint, incomplete}`. "
        "Sem o axioma explícito, o modelo aplica intuição geral e rejeita a violação.",
        "",
        fmt_case("US-12", "baseline"),
        "",
        "### 3. Contradições semanticamente óbvias detectadas sem identificação formal (US-10, US-13, US-14)",
        "",
        "O baseline acertou `status=violacao` e `tipo_erro=contradicao`, mas não retornou o "
        "código da restrição (por design, já que o prompt não expõe `R1`–`R8`). "
        "Em `US-14`, o modelo utilizou espontaneamente vocabulário UFO (*\"classes com rigidez diferente\"*).",
        "",
    ])
    for sid in ("US-10", "US-13", "US-14"):
        lines.append(fmt_case(sid, "baseline"))

    lines.extend([
        "",
        "### 4. Anti-rigidez relacional não capturada (US-15)",
        "",
        "O raciocínio genérico considera logicamente coerente declarar explicitamente a ausência "
        "de vínculos. Falta-lhe o compromisso ontológico de que um `«role»` anti-rígido depende "
        "existencialmente de participação em uma relação fundante.",
        "",
        fmt_case("US-15", "baseline"),
        "",
        "---",
        "",
        "## Divergência residual no cenário Augmented (US-15)",
        "",
        "Embora o cenário `augmented` tenha alcançado 100% em `status`, identificação de "
        "restrição e acerto estrito, houve **uma divergência** em campos secundários "
        "(`tipo_erro` e `entidade_faltante`) na história `US-15`:",
        "",
        fmt_case("US-15", "augmented"),
        "",
        "**Causa raiz identificada:** na versão original de `prompts/augmented.txt` usada na "
        "execução de 15/12/2026, a definição operacional de `\"omissao\"` incluía explicitamente "
        "`R7d` (*\"ou por uma condição relacional de role (R7d)\"*), enquanto "
        "`data/user_stories.json` rotula `US-15` como `\"contradicao\"`. Portanto, a divergência "
        "não decorreu apenas da natureza ambígua de `R7d`, mas principalmente de um desalinhamento "
        "entre a instrução do prompt e o *ground truth*. Os prompts refinados em "
        "`prompts/augmented.txt` corrigem essa distinção para futuras execuções.",
        "",
    ])

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Análise qualitativa salva em {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
