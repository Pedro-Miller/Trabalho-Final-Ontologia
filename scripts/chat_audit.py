#!/usr/bin/env python3
"""Auditoria interativa multi-turno fundamentada no ReqON (condição augmented).

Uso:
    python3 scripts/chat_audit.py US-05
    python3 scripts/chat_audit.py --help

Comandos durante a sessão:
    /test <texto>   Re-audita uma história corrigida em modo JSON estrito (temperature=0.0)
    /save           Salva o log da sessão em data/results/chat_logs/
    /quit           Salva e encerra a sessão
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_restrictions_block import build_restrictions_block  # noqa: E402
from run_audit import (  # noqa: E402
    API_BASE,
    ENV_PATH,
    HTTP_TIMEOUT,
    PROMPT_AUGMENTED,
    RESTRICTIONS_PATH,
    STORIES_PATH,
    call_gemini,
    extract_text,
    load_env,
    parse_json_robust,
    validate_audit_schema,
)

CHAT_LOGS_DIR = REPO_ROOT / "data" / "results" / "chat_logs"


def call_gemini_chat(system_prompt: str, contents: list, model: str, api_key: str) -> dict:
    url = f"{API_BASE}/{model}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.2},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def save_session_log(story_id: str, model: str, session_log: dict) -> Path:
    CHAT_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = CHAT_LOGS_DIR / f"{story_id}_{model}_{ts}.json"
    out.write_text(json.dumps(session_log, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def build_system_prompt(restrictions_block: str, story_obj: dict) -> str:
    return (
        "Você é um auditor interativo de Engenharia de Requisitos fundamentado na ontologia "
        "ReqON (UFO). Explique violações, proponha reparos concretos na história, avalie se "
        "relaxar uma restrição do modelo seria justificável à luz da UFO e sinalize violações "
        "colaterais quando relevantes. Mantenha postura normativa de auditor: avalie a "
        "conformidade da história contra o modelo fornecido e indique claramente quando uma "
        "pergunta sair do escopo das restrições abaixo.\n\n"
        f"Restrições do ReqON:\n{restrictions_block}\n\n"
        f"História em foco ({story_obj['id']}):\n{story_obj['story']}\n"
        f"Ground truth de referência: {json.dumps(story_obj['ground_truth'], ensure_ascii=False)}"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Auditoria interativa multi-turno fundamentada no ReqON (condição augmented)."
    )
    parser.add_argument(
        "story_id",
        help="ID da história em data/user_stories.json (ex.: US-05, US-12, US-15).",
    )
    parser.add_argument(
        "--stories",
        type=Path,
        default=STORIES_PATH,
        help="Caminho alternativo para o JSON de histórias (ex.: data/user_stories_extended.json).",
    )
    args = parser.parse_args()

    stories = json.loads(args.stories.read_text(encoding="utf-8"))
    story_map = {s["id"]: s for s in stories}
    if args.story_id not in story_map:
        available = ", ".join(sorted(story_map))
        raise SystemExit(
            f"[ERRO] História {args.story_id!r} não encontrada em {args.stories}. "
            f"Disponíveis: {available}"
        )

    load_env(ENV_PATH)
    api_key = os.environ.get("GEMINI_API_KEY")
    model = os.environ.get("GEMINI_MODEL")
    if not api_key or not model:
        raise SystemExit("[ERRO] GEMINI_API_KEY e GEMINI_MODEL precisam estar no .env.")

    story_obj = story_map[args.story_id]
    regras = json.loads(RESTRICTIONS_PATH.read_text(encoding="utf-8"))
    restrictions_block = build_restrictions_block(regras)
    prompt_augmented_tpl = PROMPT_AUGMENTED.read_text(encoding="utf-8")
    system_prompt = build_system_prompt(restrictions_block, story_obj)

    contents = []
    session_log = {
        "story_id": args.story_id,
        "model": model,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "story": story_obj["story"],
        "ground_truth": story_obj["ground_truth"],
        "turns": [],
        "tests": [],
    }

    print(f"=== Auditoria interativa ReqON | {args.story_id} | modelo={model} ===")
    print(f"História: {story_obj['story']}")
    print("Comandos: /test <história corrigida> | /save | /quit\n")

    while True:
        try:
            user_input = input("Você> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user_input:
            continue
        if user_input.lower() == "/quit":
            break
        if user_input.lower() == "/save":
            path = save_session_log(args.story_id, model, session_log)
            print(f"[OK] Sessão salva em {path}")
            continue
        if user_input.lower().startswith("/test "):
            candidate = user_input[6:].strip()
            prompt = prompt_augmented_tpl.replace("{story}", candidate).replace(
                "{restrictions_block}", restrictions_block
            )
            try:
                resp = call_gemini(prompt, model, api_key)
                text = extract_text(resp)
                ok, parsed = parse_json_robust(text)
                schema_ok, schema_errors = (
                    validate_audit_schema(parsed, condition="augmented")
                    if ok
                    else (False, ["falha no parsing JSON"])
                )
                print(f"[TEST] parse_ok={ok} schema_ok={schema_ok}")
                print(text)
                session_log["tests"].append({
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "candidate_story": candidate,
                    "raw_response": text,
                    "parse_ok": ok,
                    "schema_ok": schema_ok,
                    "schema_errors": schema_errors,
                })
            except urllib.error.URLError as exc:
                print(f"[ERRO] Falha na chamada /test: {exc}")
            continue

        contents.append({"role": "user", "parts": [{"text": user_input}]})
        try:
            resp = call_gemini_chat(system_prompt, contents, model, api_key)
            reply = extract_text(resp)
        except urllib.error.URLError as exc:
            contents.pop()
            print(f"[ERRO] Falha na chamada ao modelo: {exc}")
            continue

        contents.append({"role": "model", "parts": [{"text": reply}]})
        usage = resp.get("usageMetadata") or {}
        print(f"\nAuditor> {reply}\n")
        session_log["turns"].append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user": user_input,
            "assistant": reply,
            "tokens": {
                "prompt": usage.get("promptTokenCount"),
                "candidates": usage.get("candidatesTokenCount"),
                "total": usage.get("totalTokenCount"),
            },
        })

    if session_log["turns"] or session_log["tests"]:
        path = save_session_log(args.story_id, model, session_log)
        print(f"[OK] Sessão salva em {path}")


if __name__ == "__main__":
    main()
