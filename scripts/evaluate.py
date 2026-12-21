#!/usr/bin/env python3
"""Avalia os resultados em data/results/results_raw.json contra data/user_stories.json.

Calcula:
  - Métricas de tokens (prompt, saída/candidates, total, média/chamada, razão)
  - Acurácia de `status` (global e por categoria)
  - Taxa de identificação de `restricao_violada` (apenas violações; respeita `restricoes_aceitas`)
  - Acerto estrito (`status` + `restricao_violada` em todas as histórias)
  - Acurácia de `tipo_erro` e `entidade_faltante`
  - Matriz de confusão 2×2 completa (`valido/valido`, `valido/violacao`, `violacao/valido`, `violacao/violacao`)
  - Lista detalhada de divergências com justificativa completa

Saída: data/results/metrics.json
"""

import json
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_PATH = REPO_ROOT / "data" / "results" / "results_raw.json"
STORIES_PATH = REPO_ROOT / "data" / "user_stories.json"
OUTPUT_PATH = REPO_ROOT / "data" / "results" / "metrics.json"

CATEGORIES = ("valida", "omissao", "contradicao", "estrutural_ufo")
CONDITIONS = ("baseline", "augmented")


def evaluate_condition(entries: list, story_by_id: dict, condition: str) -> dict:
    n = len(entries)
    prompt_tokens = sum((e.get("tokens") or {}).get("prompt") or 0 for e in entries)
    candidate_tokens = sum((e.get("tokens") or {}).get("candidates") or 0 for e in entries)
    total_tokens = sum((e.get("tokens") or {}).get("total") or 0 for e in entries)
    thoughts_tokens = sum((e.get("tokens") or {}).get("thoughts") or 0 for e in entries)

    status_ok = 0
    rest_ok = 0
    rest_total = 0
    strict_ok = 0
    tipo_ok = 0
    ent_ok = 0

    confusion = {
        "valido/valido": 0,
        "valido/violacao": 0,
        "violacao/valido": 0,
        "violacao/violacao": 0,
    }

    by_category = {
        cat: {
            "n": 0,
            "status_correct": 0,
            "status_accuracy": 0.0,
            "restriction_correct": 0,
            "restriction_total": 0,
            "restriction_accuracy": None,
        }
        for cat in CATEGORIES
    }

    divergences = []

    for e in entries:
        sid = e["story_id"]
        story_obj = story_by_id[sid]
        cat = story_obj["categoria"]
        gt = story_obj["ground_truth"]
        pred = e.get("parsed") or {}

        gt_status = gt.get("status")
        pred_status = pred.get("status")
        gt_tipo = gt.get("tipo_erro")
        pred_tipo = pred.get("tipo_erro")
        gt_ent = gt.get("entidade_faltante")
        pred_ent = pred.get("entidade_faltante")
        gt_rest = gt.get("restricao_violada")
        pred_rest = pred.get("restricao_violada")
        accepted_rests = gt.get("restricoes_aceitas") or ([gt_rest] if gt_rest else [])

        by_category[cat]["n"] += 1

        ckey = f"{gt_status}/{pred_status}"
        if ckey in confusion:
            confusion[ckey] += 1

        s_match = pred_status == gt_status
        t_match = pred_tipo == gt_tipo
        e_match = pred_ent == gt_ent

        if s_match:
            status_ok += 1
            by_category[cat]["status_correct"] += 1
        if t_match:
            tipo_ok += 1
        if e_match:
            ent_ok += 1

        if gt_status == "violacao":
            rest_total += 1
            by_category[cat]["restriction_total"] += 1
            r_match = pred_rest in accepted_rests
            if r_match:
                rest_ok += 1
                by_category[cat]["restriction_correct"] += 1
        else:
            r_match = pred_rest is None

        if s_match and r_match:
            strict_ok += 1

        if not (s_match and r_match and t_match and e_match):
            divergences.append({
                "story_id": sid,
                "categoria": cat,
                "story": story_obj["story"],
                "ground_truth": gt,
                "predicted": pred,
                "matches": {
                    "status": s_match,
                    "restriction": r_match,
                    "tipo_erro": t_match,
                    "entidade_faltante": e_match,
                },
            })

    for cat in CATEGORIES:
        d = by_category[cat]
        d["status_accuracy"] = round(d["status_correct"] / d["n"], 4) if d["n"] else 0.0
        if d["restriction_total"] > 0:
            d["restriction_accuracy"] = round(
                d["restriction_correct"] / d["restriction_total"], 4
            )

    tokens_info = {
        "prompt_total": prompt_tokens,
        "candidates_total": candidate_tokens,
        "total": total_tokens,
        "mean_per_call": round(total_tokens / n, 2) if n else 0.0,
    }
    if thoughts_tokens:
        tokens_info["thoughts_total"] = thoughts_tokens

    return {
        "n": n,
        "tokens": tokens_info,
        "status_accuracy": {
            "correct": status_ok,
            "total": n,
            "rate": round(status_ok / n, 4) if n else 0.0,
        },
        "restriction_identification_rate": {
            "correct": rest_ok,
            "total": rest_total,
            "rate": round(rest_ok / rest_total, 4) if rest_total else 0.0,
            "note": (
                "0% por design: o prompt baseline instrui restricao_violada=null."
                if condition == "baseline"
                else "Considera restricoes_aceitas (ex.: US-10 aceita R3 ou R8)."
            ),
        },
        "strict_accuracy": {
            "correct": strict_ok,
            "total": n,
            "rate": round(strict_ok / n, 4) if n else 0.0,
            "definition": "status == gt.status E restricao_violada compatível com ground truth (inclui null em válidas).",
        },
        "tipo_erro_accuracy": {
            "correct": tipo_ok,
            "total": n,
            "rate": round(tipo_ok / n, 4) if n else 0.0,
        },
        "entidade_faltante_accuracy": {
            "correct": ent_ok,
            "total": n,
            "rate": round(ent_ok / n, 4) if n else 0.0,
        },
        "confusion_matrix": confusion,
        "by_category": by_category,
        "divergences": divergences,
    }


def main():
    if not RESULTS_PATH.exists():
        raise SystemExit(f"[ERRO] {RESULTS_PATH} não encontrado.")
    if not STORIES_PATH.exists():
        raise SystemExit(f"[ERRO] {STORIES_PATH} não encontrado.")

    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    stories = json.loads(STORIES_PATH.read_text(encoding="utf-8"))
    story_by_id = {s["id"]: s for s in stories}

    grouped = defaultdict(list)
    for entry in results:
        grouped[entry["condition"]].append(entry)

    models = sorted({e.get("model") for e in results if e.get("model")})
    parse_ok_count = sum(1 for e in results if e.get("parse_ok"))
    error_count = sum(1 for e in results if e.get("error"))

    conditions_out = {}
    for cond in CONDITIONS:
        entries = grouped.get(cond, [])
        conditions_out[cond] = evaluate_condition(entries, story_by_id, cond)

    b_tot = conditions_out["baseline"]["tokens"]["total"]
    a_tot = conditions_out["augmented"]["tokens"]["total"]
    ratio = round(a_tot / b_tot, 4) if b_tot else None
    b_prompt = conditions_out["baseline"]["tokens"]["prompt_total"]
    a_prompt = conditions_out["augmented"]["tokens"]["prompt_total"]
    prompt_ratio = round(a_prompt / b_prompt, 4) if b_prompt else None

    metrics = {
        "metadata": {
            "models": models,
            "total_calls": len(results),
            "parse_ok": parse_ok_count,
            "errors": error_count,
            "n_stories": len(stories),
        },
        "token_comparison": {
            "baseline_total": b_tot,
            "augmented_total": a_tot,
            "total_ratio_augmented_vs_baseline": ratio,
            "prompt_ratio_augmented_vs_baseline": prompt_ratio,
        },
        "conditions": conditions_out,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[OK] Métricas salvas em {OUTPUT_PATH}")
    print(f"  Chamadas: {len(results)} | parse_ok: {parse_ok_count}/{len(results)} | erros: {error_count}")
    print(f"  Modelos: {', '.join(models)}")
    print(f"  Tokens: baseline={b_tot} (média {conditions_out['baseline']['tokens']['mean_per_call']}) | "
          f"augmented={a_tot} (média {conditions_out['augmented']['tokens']['mean_per_call']}) | razão={ratio:.2f}x")
    for cond in CONDITIONS:
        c = conditions_out[cond]
        print(f"\n  [{cond}]")
        print(f"    status_accuracy:     {c['status_accuracy']['correct']}/{c['status_accuracy']['total']} ({c['status_accuracy']['rate']*100:.1f}%)")
        print(f"    restriction_id:      {c['restriction_identification_rate']['correct']}/{c['restriction_identification_rate']['total']} ({c['restriction_identification_rate']['rate']*100:.1f}%)")
        print(f"    strict_accuracy:     {c['strict_accuracy']['correct']}/{c['strict_accuracy']['total']} ({c['strict_accuracy']['rate']*100:.1f}%)")
        print(f"    tipo_erro_accuracy:  {c['tipo_erro_accuracy']['correct']}/{c['tipo_erro_accuracy']['total']} ({c['tipo_erro_accuracy']['rate']*100:.1f}%)")
        print(f"    entidade_faltante:   {c['entidade_faltante_accuracy']['correct']}/{c['entidade_faltante_accuracy']['total']} ({c['entidade_faltante_accuracy']['rate']*100:.1f}%)")
        print(f"    confusion_matrix:    {c['confusion_matrix']}")


if __name__ == "__main__":
    main()
