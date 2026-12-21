#!/usr/bin/env python3
"""Executa a auditoria automática: histórias × 2 condições (baseline e augmented) via Gemini.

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

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_restrictions_block import build_restrictions_block  # noqa: E402

# --- Configuração ---
ENV_PATH = REPO_ROOT / ".env"
STORIES_PATH = REPO_ROOT / "data" / "user_stories.json"
RESTRICTIONS_PATH = REPO_ROOT / "data" / "restricoes.json"
PROMPT_BASELINE = REPO_ROOT / "prompts" / "baseline.txt"
PROMPT_AUGMENTED = REPO_ROOT / "prompts" / "augmented.txt"
RESULTS_PATH = REPO_ROOT / "data" / "results" / "results_raw.json"

DELAY_BETWEEN_CALLS = 4.5  # segundos (free tier ~15 RPM)
MAX_RETRIES = 4  # 1 tentativa inicial + até 4 retries = máx. 5 tentativas por chamada
BACKOFF_SECONDS = [2, 5, 10, 20]
HTTP_TIMEOUT = 60  # segundos

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

REQUIRED_KEYS = (
    "status",
    "tipo_erro",
    "restricao_violada",
    "entidade_faltante",
    "justificativa",
)
VALID_STATUS = {"valido", "violacao"}
VALID_TIPO_ERRO = {"nenhum", "omissao", "contradicao"}
VALID_RULES = {
    "R1", "R2", "R3", "R4", "R5", "R6",
    "R7a", "R7b", "R7c", "R7d", "R7e", "R8",
}


def load_env(path: Path) -> None:
    if not path.exists():
        raise SystemExit(
            f"[ERRO] {path} não encontrado. Crie o .env com GEMINI_API_KEY e GEMINI_MODEL."
        )
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def call_gemini(prompt: str, model: str, api_key: str) -> dict:
    url = f"{API_BASE}/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.0,
            "responseMimeType": "application/json",
        },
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


def extract_text(response: dict) -> str:
    try:
        parts = response["candidates"][0]["content"]["parts"]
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


def validate_audit_schema(parsed, condition: str = "augmented"):
    """Valida chaves obrigatórias e enums do JSON retornado pela LLM."""
    errors = []
    if not isinstance(parsed, dict):
        return False, ["resposta JSON não é um objeto"]

    for key in REQUIRED_KEYS:
        if key not in parsed:
            errors.append(f"chave obrigatória ausente: {key}")

    status = parsed.get("status")
    if status not in VALID_STATUS:
        errors.append(f"status inválido: {status!r}")

    tipo_erro = parsed.get("tipo_erro")
    if tipo_erro not in VALID_TIPO_ERRO:
        errors.append(f"tipo_erro inválido: {tipo_erro!r}")

    restr = parsed.get("restricao_violada")
    if condition == "baseline":
        if restr is not None:
            errors.append(f"baseline deve retornar restricao_violada=null (recebeu {restr!r})")
    else:
        if restr is not None and restr not in VALID_RULES:
            errors.append(f"restricao_violada inválida: {restr!r}")

    if "entidade_faltante" in parsed and parsed["entidade_faltante"] is not None:
        if not isinstance(parsed["entidade_faltante"], str):
            errors.append("entidade_faltante deve ser string ou null")

    if "justificativa" in parsed and not isinstance(parsed["justificativa"], str):
        errors.append("justificativa deve ser string")

    return len(errors) == 0, errors


def load_results() -> list:
    if not RESULTS_PATH.exists():
        return []
    try:
        data = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(
            f"[ERRO] {RESULTS_PATH} está corrompido ({exc}). "
            "Corrija ou faça backup do arquivo antes de rodar novamente para evitar perda de dados."
        ) from exc
    if not isinstance(data, list):
        raise SystemExit(f"[ERRO] {RESULTS_PATH} deveria conter uma lista JSON.")
    return data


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

    pending = []
    for h in historias:
        for condition, tpl in [("baseline", prompt_baseline), ("augmented", prompt_augmented_tpl)]:
            if (h["id"], condition) in seen:
                print(f"[SKIP] {h['id']} / {condition} já existe.")
                continue
            pending.append((h, condition, tpl))

    if limit is not None:
        pending = pending[:limit]

    for idx, (h, condition, tpl) in enumerate(pending):
        sid = h["id"]
        story = h["story"]
        prompt = tpl.replace("{story}", story).replace("{restrictions_block}", restrictions_block)
        print(f"[CALL {idx + 1}/{len(pending)}] {sid} / {condition} ...")

        attempt = 0
        response = None
        error = None
        t0 = time.monotonic()
        while attempt <= MAX_RETRIES:
            try:
                response = call_gemini(prompt, model, api_key)
                error = None
                break
            except urllib.error.HTTPError as e:
                code = e.code
                body = e.read().decode("utf-8", errors="replace")[:300]
                if code in (503, 429, 500) and attempt < MAX_RETRIES:
                    wait = BACKOFF_SECONDS[min(attempt, len(BACKOFF_SECONDS) - 1)]
                    print(f"  [RETRY {attempt + 1}/{MAX_RETRIES}] HTTP {code}, aguardando {wait}s ...")
                    time.sleep(wait)
                    attempt += 1
                    error = f"HTTP {code}: {body}"
                    continue
                error = f"HTTP {code}: {body}"
                break
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                if attempt < MAX_RETRIES:
                    wait = BACKOFF_SECONDS[min(attempt, len(BACKOFF_SECONDS) - 1)]
                    print(f"  [RETRY {attempt + 1}/{MAX_RETRIES}] erro de rede ({e}), aguardando {wait}s ...")
                    time.sleep(wait)
                    attempt += 1
                    error = str(e)
                    continue
                error = str(e)
                break

        latency_ms = round((time.monotonic() - t0) * 1000)
        attempts_used = attempt + 1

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
                "schema_ok": False,
                "schema_errors": ["sem resposta da API"],
                "tokens": None,
                "attempts": attempts_used,
                "latency_ms": latency_ms,
                "error": error,
            }
        else:
            text = extract_text(response)
            ok, parsed = parse_json_robust(text)
            schema_ok, schema_errors = (
                validate_audit_schema(parsed, condition=condition)
                if ok
                else (False, ["falha no parsing JSON"])
            )
            usage = response.get("usageMetadata") or {}
            tokens = {
                "prompt": usage.get("promptTokenCount"),
                "candidates": usage.get("candidatesTokenCount"),
                "total": usage.get("totalTokenCount"),
            }
            if usage.get("thoughtsTokenCount") is not None:
                tokens["thoughts"] = usage.get("thoughtsTokenCount")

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
                "schema_ok": schema_ok,
                "schema_errors": schema_errors,
                "tokens": tokens,
                "attempts": attempts_used,
                "latency_ms": latency_ms,
                "error": None,
            }

        all_entries.append(entry)
        seen.add((sid, condition))
        save_results(all_entries)
        print(
            f"  [OK] parse_ok={entry['parse_ok']} schema_ok={entry['schema_ok']} "
            f"attempts={entry['attempts']} latency_ms={entry['latency_ms']} tokens={entry['tokens']}"
        )

        # Não aguarda após a última chamada
        if idx < len(pending) - 1:
            time.sleep(DELAY_BETWEEN_CALLS)

    _summary(all_entries)


def _summary(entries: list) -> None:
    print("\n" + "=" * 60)
    print(f"Total em {RESULTS_PATH}: {len(entries)}")
    ok = sum(1 for e in entries if e.get("parse_ok"))
    schema_ok = sum(1 for e in entries if e.get("schema_ok", e.get("parse_ok")))
    err = sum(1 for e in entries if e.get("error"))
    print(f"  parse_ok=True:  {ok}")
    print(f"  schema_ok=True: {schema_ok}")
    print(f"  com erro:       {err}")
    print("=" * 60)


if __name__ == "__main__":
    run()
