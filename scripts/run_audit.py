#!/usr/bin/env python3
"""Executa a auditoria automática: 15 histórias × 2 condições = 30 chamadas ao Gemini.

Uso:
    python3 scripts/run_audit.py           # roda tudo (resume automático)
    python3 scripts/run_audit.py 4         # roda só 4 chamadas novas (teste)

Saída: data/results/results_raw.json
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# --- Configuração ---
ENV_PATH = Path(".env")
STORIES_PATH = Path("data/user_stories.json")
RESTRICTIONS_PATH = Path("data/restricoes.json")
PROMPT_BASELINE = Path("prompts/baseline.txt")
PROMPT_AUGMENTED = Path("prompts/augmented.txt")
RESULTS_PATH = Path("data/results/results_raw.json")

DELAY_BETWEEN_CALLS = 4.5  # segundos (free tier ~15 RPM)
MAX_RETRIES = 4
BACKOFF_SECONDS = [2, 5, 10, 20]
HTTP_TIMEOUT = 60  # segundos

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def load_env(path: Path) -> None:
    if not path.exists():
        raise SystemExit(f"[ERRO] {path} não encontrado. Crie o .env com GEMINI_API_KEY e GEMINI_MODEL.")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def build_restrictions_block(regras: list) -> str:
    linhas = []
    for r in regras:
        linha = f"{r['id']}: {(r.get('regra_nl') or '').strip()}"
        exemplo = r.get("exemplo_violacao")
        if exemplo:
            linha += f" Exemplo de violação: {exemplo}"
        linhas.append(linha)
    return "\n".join(linhas)


def call_gemini(prompt: str, model: str, api_key: str) -> dict:
    url = f"{API_BASE}/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.0,
            "responseMimeType": "application/json",
        },
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def extract_text(response: dict) -> str:
    try:
        parts = response["candidates"][0]["content"]["parts"]
        # Pega todos os parts e concatena os textos
        return "".join(p.get("text", "") for p in parts if isinstance(p, dict))
    except (KeyError, IndexError, TypeError):
        return ""


def parse_json_robust(text: str):
    if not text:
        return False, None
    try:
        return True, json.loads(text)
    except json.JSONDecodeError:
        pass
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return True, json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if m:
        try:
            return True, json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return False, None


def load_results() -> list:
    if not RESULTS_PATH.exists():
        return []
    try:
        return json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def save_results(entries: list) -> None:
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = RESULTS_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(RESULTS_PATH)


def run():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else None

    load_env(ENV_PATH)
    api_key = os.environ.get("GEMINI_API_KEY")
    model = os.environ.get("GEMINI_MODEL")
    if not api_key or not model:
        raise SystemExit("[ERRO] GEMINI_API_KEY e GEMINI_MODEL precisam estar no .env.")

    historias = json.loads(STORIES_PATH.read_text(encoding="utf-8"))
    regras = json.loads(RESTRICTIONS_PATH.read_text(encoding="utf-8"))
    prompt_baseline = PROMPT_BASELINE.read_text(encoding="utf-8")
    prompt_augmented_tpl = PROMPT_AUGMENTED.read_text(encoding="utf-8")
    restrictions_block = build_restrictions_block(regras)

    all_entries = load_results()
    seen = {(e.get("story_id"), e.get("condition")) for e in all_entries}

    total_calls = 0
    for h in historias:
        sid = h["id"]
        story = h["story"]
        for condition, tpl in [("baseline", prompt_baseline), ("augmented", prompt_augmented_tpl)]:
            key = (sid, condition)
            if key in seen:
                print(f"[SKIP] {sid} / {condition} já existe.")
                continue
            if limit is not None and total_calls >= limit:
                print(f"[LIMIT] atingido ({limit} chamadas nesta execução). Pare.")
                _summary(all_entries)
                return

            prompt = tpl.replace("{story}", story).replace("{restrictions_block}", restrictions_block)
            print(f"[CALL] {sid} / {condition} ...")
            total_calls += 1

            attempt = 0
            response = None
            error = None
            while attempt <= MAX_RETRIES:
                try:
                    response = call_gemini(prompt, model, api_key)
                    error = None
                    break
                except urllib.error.HTTPError as e:
                    code = e.code
                    body = e.read().decode("utf-8", errors="replace")[:300]
                    if code in (503, 429, 500):
                        wait = BACKOFF_SECONDS[min(attempt, len(BACKOFF_SECONDS) - 1)]
                        print(f"  [RETRY {attempt+1}] HTTP {code}, aguardando {wait}s ...")
                        time.sleep(wait)
                        attempt += 1
                        error = f"HTTP {code}: {body}"
                        continue
                    error = f"HTTP {code}: {body}"
                    break
                except (urllib.error.URLError, TimeoutError, OSError) as e:
                    wait = BACKOFF_SECONDS[min(attempt, len(BACKOFF_SECONDS) - 1)]
                    print(f"  [RETRY {attempt+1}] erro de rede ({e}), aguardando {wait}s ...")
                    time.sleep(wait)
                    attempt += 1
                    error = str(e)
                    continue

            if response is None:
                entry = {
                    "story_id": sid,
                    "condition": condition,
                    "model": model,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "story": story,
                    "ground_truth": h["ground_truth"],
                    "raw_response": None,
                    "parsed": None,
                    "parse_ok": False,
                    "tokens": None,
                    "error": error,
                }
            else:
                text = extract_text(response)
                ok, parsed = parse_json_robust(text)
                usage = response.get("usageMetadata") or {}
                entry = {
                    "story_id": sid,
                    "condition": condition,
                    "model": model,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "story": story,
                    "ground_truth": h["ground_truth"],
                    "raw_response": text,
                    "parsed": parsed if ok else None,
                    "parse_ok": ok,
                    "tokens": {
                        "prompt": usage.get("promptTokenCount"),
                        "candidates": usage.get("candidatesTokenCount"),
                        "total": usage.get("totalTokenCount"),
                    },
                    "error": None,
                }

            all_entries.append(entry)
            seen.add(key)
            save_results(all_entries)
            print(f"  [OK] parse_ok={entry['parse_ok']} tokens={entry['tokens']}")

            time.sleep(DELAY_BETWEEN_CALLS)

    _summary(all_entries)


def _summary(entries: list) -> None:
    print("\n" + "=" * 60)
    print(f"Total em {RESULTS_PATH}: {len(entries)}")
    ok = sum(1 for e in entries if e.get("parse_ok"))
    err = sum(1 for e in entries if e.get("error"))
    print(f"  parse_ok=True: {ok}")
    print(f"  com erro:      {err}")
    print("=" * 60)


if __name__ == "__main__":
    run()