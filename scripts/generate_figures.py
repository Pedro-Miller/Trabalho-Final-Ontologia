#!/usr/bin/env python3
"""Gera as figuras do relatório em 300 DPI a partir de data/results/metrics.json.

Saídas:
  - report/figures/fig1_tokens.png
  - report/figures/fig2_status_by_category.png
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
METRICS_PATH = REPO_ROOT / "data" / "results" / "metrics.json"
FIGURES_DIR = REPO_ROOT / "report" / "figures"

COLOR_BASELINE = "#6B7280"
COLOR_BASELINE_OUT = "#9CA3AF"
COLOR_AUGMENTED = "#1B365D"
COLOR_AUGMENTED_OUT = "#4A7BB5"


def fmt_pt_int(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def fmt_pt_float(x: float, decimals: int = 1) -> str:
    return f"{x:.{decimals}f}".replace(".", ",")


def plot_tokens(metrics: dict, out_path: Path) -> None:
    b = metrics["conditions"]["baseline"]["tokens"]
    a = metrics["conditions"]["augmented"]["tokens"]
    ratio = metrics["token_comparison"]["total_ratio_augmented_vs_baseline"]

    labels = ["Baseline\n(15 chamadas)", "Augmented\n(15 chamadas)"]
    prompts = [b["prompt_total"], a["prompt_total"]]
    cands = [b["candidates_total"], a["candidates_total"]]
    totals = [b["total"], a["total"]]

    x = np.arange(len(labels))
    width = 0.52

    fig, ax = plt.subplots(figsize=(6.8, 4.4), dpi=300)
    fig.patch.set_facecolor("white")

    # Barras empilhadas: prompt + saída
    ax.bar(
        x[0], prompts[0], width, color=COLOR_BASELINE, label="Tokens de entrada (prompt)"
    )
    ax.bar(
        x[0], cands[0], width, bottom=prompts[0], color=COLOR_BASELINE_OUT, label="Tokens de saída (resposta)"
    )
    ax.bar(
        x[1], prompts[1], width, color=COLOR_AUGMENTED
    )
    ax.bar(
        x[1], cands[1], width, bottom=prompts[1], color=COLOR_AUGMENTED_OUT
    )

    ymax = max(totals) * 1.22
    ax.set_ylim(0, ymax)

    for i in range(2):
        ax.text(
            x[i],
            totals[i] + ymax * 0.025,
            f"{fmt_pt_int(totals[i])}\n({fmt_pt_int(prompts[i])} + {fmt_pt_int(cands[i])})",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#1F2937",
        )

    # Anotação da razão
    ax.annotate(
        f"Razão: {fmt_pt_float(ratio, 2)}×",
        xy=(0.5, totals[1] * 0.58),
        ha="center",
        va="center",
        fontsize=10,
        fontweight="bold",
        color="#1B365D",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#EEF2F7", edgecolor="#1B365D", linewidth=1.0),
    )

    ax.set_ylabel("Tokens totais (15 chamadas por condição)", fontsize=10, color="#1F2937")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10.5, color="#1F2937")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: fmt_pt_int(int(v))))
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")

    # Legenda customizada neutra para entrada vs saída
    from matplotlib.patches import Patch
    legend_handles = [
        Patch(facecolor=COLOR_AUGMENTED, label="Entrada (prompt) — Augmented"),
        Patch(facecolor=COLOR_AUGMENTED_OUT, label="Saída (resposta) — Augmented"),
        Patch(facecolor=COLOR_BASELINE, label="Entrada (prompt) — Baseline"),
        Patch(facecolor=COLOR_BASELINE_OUT, label="Saída (resposta) — Baseline"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.18),
        ncol=2,
        frameon=False,
        fontsize=8.5,
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_status_by_category(metrics: dict, out_path: Path) -> None:
    cats = [
        ("valida", "Válida\n(n=4)"),
        ("omissao", "Omissão\n(n=4)"),
        ("contradicao", "Contradição\n(n=4)"),
        ("estrutural_ufo", "Estrutural UFO\n(n=3)"),
    ]

    labels = [lbl for _, lbl in cats]
    b_vals = [metrics["conditions"]["baseline"]["by_category"][k]["status_accuracy"] * 100 for k, _ in cats]
    a_vals = [metrics["conditions"]["augmented"]["by_category"][k]["status_accuracy"] * 100 for k, _ in cats]

    x = np.arange(len(cats))
    width = 0.36

    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=300)
    fig.patch.set_facecolor("white")

    rects_b = ax.bar(x - width / 2, b_vals, width, label="Baseline (sem ontologia)", color=COLOR_BASELINE)
    rects_a = ax.bar(x + width / 2, a_vals, width, label="Augmented (com ReqON/UFO)", color=COLOR_AUGMENTED)

    ax.set_ylim(0, 118)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["0%", "20%", "40%", "60%", "80%", "100%"], fontsize=9.5)

    for rects in (rects_b, rects_a):
        for r in rects:
            h = r.get_height()
            ax.text(
                r.get_x() + r.get_width() / 2,
                h + 2.2,
                f"{fmt_pt_float(h, 1)}%",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color="#1F2937",
            )

    ax.set_ylabel("Acurácia de status (%)", fontsize=10, color="#1F2937")
    ax.set_xlabel("Categoria", fontsize=10, color="#1F2937", labelpad=6)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.8, color="#1F2937")
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.13),
        ncol=2,
        frameon=False,
        fontsize=9.5,
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    f1 = FIGURES_DIR / "fig1_tokens.png"
    f2 = FIGURES_DIR / "fig2_status_by_category.png"
    plot_tokens(metrics, f1)
    plot_status_by_category(metrics, f2)
    print(f"[OK] Figuras geradas:\n  - {f1}\n  - {f2}")


if __name__ == "__main__":
    main()
