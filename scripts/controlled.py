"""Rodada pareada com quatro condições. Reutiliza A e C após verificar o manifesto."""
import argparse
import json
import os
from pathlib import Path

import run_audit as audit
from evaluate import validate_pairs, evaluate_condition

ROOT = audit.REPO_ROOT
V2 = ROOT / "runs/v2"
OUT = ROOT / "runs/v3"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def prepare():
    previous = read(V2 / "manifest.json")
    stories = read(audit.STORIES_PATH)
    if previous["stories"] != stories or previous["generation"] != audit.GENERATION:
        raise ValueError("Dados ou parâmetros diferentes da rodada v2")
    raw = read(V2 / "results_raw.json")
    validate_pairs(raw, stories, previous["model"])
    block = audit.build_restrictions_block(read(audit.RESTRICTIONS_PATH))
    base = audit.PROMPT_BASELINE.read_text(encoding="utf8")
    tpl = audit.PROMPT_AUGMENTED.read_text(encoding="utf8")
    directory = ROOT / "prompts"
    brief = (directory / "simple_controlled.txt").read_text(encoding="utf8").splitlines()
    changes = {line.split(":")[0]: line for line in brief}
    if set(changes) != {"R1", "R2", "R4", "R5", "R6"}:
        raise ValueError("Regras simplificadas inesperadas")
    short = "\n".join(changes.get(line.split(":")[0], line) for line in block.splitlines())
    examples = (directory / "examples_controlled.txt").read_text(encoding="utf8").strip()
    old, plans = [], []
    for idx, s in enumerate(stories):
        for label, template in [("baseline", base), ("augmented", tpl)]:
            text = template.replace("{restrictions_block}", block).replace("{story}", s["story"])
            old.append(dict(story_id=s["id"], condition=label, text=text))
        variants = [("simple", short), ("examples", block + "\n\n" + examples)]
        for label, rules in variants[::(-1 if idx % 2 else 1)]:
            text = tpl.replace("{restrictions_block}", rules).replace("{story}", s["story"])
            plans.append((s, label, text))
    if previous["prompts"] != old:
        raise ValueError("Os prompts A e C não coincidem com a rodada v2")
    return previous, raw, plans


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["check", "run", "evaluate"])
    args = parser.parse_args()
    prev, raw, plans = prepare()
    stories, model = prev["stories"], prev["model"]
    print(f"A e C conferidos: {len(raw)} respostas. B e D: {len(plans)} prompts.")
    if args.action == "check":
        return
    if args.action == "run":
        if audit.ENV_PATH.exists():
            audit.load_env(audit.ENV_PATH)
        if os.getenv("GEMINI_MODEL") != model or not os.getenv("GEMINI_API_KEY"):
            parser.error("Confira modelo e chave da API")
        audit.execute_plans(OUT, stories, plans, model, os.environ["GEMINI_API_KEY"])
        return
    new = read(OUT / "manifest.json")
    prompts = [dict(story_id=s["id"], condition=c, text=t) for s, c, t in plans]
    if new != dict(stories=stories, model=model, generation=audit.GENERATION, prompts=prompts):
        raise ValueError("Manifesto v3 incompatível")
    extra = read(OUT / "results_raw.json")
    if len(extra) != len(plans):
        raise ValueError("Rodada incompleta")
    metrics = {}
    for letter, label in zip("ABCD", ["baseline", "simple", "augmented", "examples"]):
        group = [e for e in raw + extra if e["condition"] == label]
        scoring = "baseline" if letter == "A" else "augmented"
        if letter in "BD":
            check = [e for e in raw if e["condition"] == "baseline"]
            validate_pairs(check + [dict(e, condition="augmented") for e in group], stories, model)
        d = evaluate_condition(group, {s["id"]:s for s in stories}, scoring)
        metrics[letter] = d
        print(letter, d["status_accuracy"], d["confusion_matrix"], d["tokens"])
    audit.save_results(OUT / "metrics.json", metrics)


if __name__ == "__main__":
    main()
