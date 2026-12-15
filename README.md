# Auditoria de User Stories com Apoio de Ontologias Fundamentadas em UFO

## Sumário
- [Ontologia reutilizada](#ontologia-reutilizada)
- [Estereótipos recuperados do artigo](#estereótipos-recuperados-do-artigo)
- [Restrições extraídas (R1–R6, R7a–R7e, R8)](#restrições-extraídas-r1r6-r7ar7e-r8)
- [O que o sistema detecta e o que não detecta](#o-que-o-sistema-detecta-e-o-que-não-detecta)
- [Setup experimental](#setup-experimental)
- [Dataset de user stories](#dataset-de-user-stories)
- [Resultados preliminares](#resultados-preliminares)
- [Como reproduzir](#como-reproduzir)
- [Estrutura do repositório](#estrutura-do-repositório)

---

## Ontologia reutilizada
- **Modelo:** ReqON (Requirements Engineering Ontology) — pacote canônico `/ReqON` (+ `/ReqON/UFO-C`, `/ReqON/RSRO`, `/ReqON/GORO`)
- **Fonte/URL:** https://github.com/OntoUML/ontouml-models/tree/master/models/duarte2018reqon
- **Artigo de referência:** Duarte et al. (2018), *Ontological Foundations for Software Requirements with a Focus on Requirements at Runtime*, Applied Ontology, DOI 10.3233/AO-180197.
- **Data de acesso:** 14/12/2025
- **Arquivos salvos em:** `data/ontologia/duarte2018reqon/` (`ontology.json`, `ontology.ttl`, `metadata.yaml`)
- **Justificativa:** Modelo oficial do OntoUML/UFO Catalog, fundamentado em UFO, voltado à Engenharia de Requisitos. Atende à diretriz de não modelar do zero.

---

## Estereótipos recuperados do artigo

O serializador JSON do OntoUML/UFO Catalog gravou `stereotype: null` em todas as classes do ReqON. Os estereótipos UFO das classes-âncora foram recuperados da especificação textual e das figuras do artigo (Duarte et al., 2018, Seções 4.4, 5 e 6) e armazenados em `data/estereotipos_reqon.json` (16 classes mapeadas).

Exemplos: `Requirement` («kind», subtipo de `Goal`); `Functional Requirement` e `Non-functional Requirement` («subkind» de `Requirement`); `Requirements Engineer` e `Requirements Stakeholder` («role» de `Stakeholder`); `Artifact` («kind»), com partições `{disjoint, complete}` entre `Simple Artifact` e `Composite Artifact`, e `{disjoint, incomplete}` entre `Information Item`, `Software Item` e `Document`.

---

## Restrições extraídas do ReqON (R1–R6, R7a–R7e, R8)

O script `scripts/extract_constraints.py` percorre `ontology.json` (pacote canônico `/ReqON`), resolve nomes/IDs e gera:
- `data/restricoes.json`: **12 regras curadas** usadas nos prompts da LLM;
- `data/restricoes_full.json`: catálogo com 33 relações canônicas do ReqON (rastreabilidade);
- `data/estereotipos_reqon.json`: mapeamento de estereótipos UFO das classes-âncora (do artigo).

### Regras de cardinalidade e obrigatoriedade
| ID | Classe / Relação ReqON | Regra em Linguagem Natural | Tipo de Erro Alvo |
|---|---|---|---|
| **R1** | `responsible for` (`HKY9aX6GAqACBBUT`) | Todo `Requirement Document` deve ter pelo menos 1 `Requirements Engineer` responsável. | Omissão |
| **R2** | `got from` (`H1.daX6GAqACBBSb`) | Todo `Requirement` deve ser obtido de pelo menos 1 `Requirements Stakeholder`. | Omissão |
| **R4** | `describes` (`HA9CSX6GAqACBBMS`) | Todo `Requirement Artifact` deve descrever exatamente 1 `Requirement` (nem 0, nem 2+). | Omissão / Contradição |
| **R5** | `interested in` (`WgDdaX6GAqACBBTD`) | Todo `Requirement Artifact` deve ter pelo menos 1 `Requirements Stakeholder` interessado. | Omissão |
| **R6** | Relação `m9btaX6GAqACBBQd` | Todo `Requirement Document` contém pelo menos 1 `Requirement Artifact`; e um `Requirement Artifact` pertence a no máximo 1 `Requirement Document`. | Omissão / Contradição |

### Regras de disjunção e completude (extraídas de `GeneralizationSet`)
| ID | GeneralizationSet / Classes | Regra em Linguagem Natural | Tipo de Erro Alvo |
|---|---|---|---|
| **R3** | `:mereological structure {disjoint, complete}` — `Simple Artifact` × `Composite Artifact` | `Requirement Artifact` e `Requirement Document`(herda de `Composite Artifact`) são disjuntos; uma entidade não pode ser ambos. | Contradição de classificação |
| **R8** | `:nature {disjoint, incomplete}` — `Information Item`, `Software Item`, `Document` | Uma instância não pode pertencer simultaneamente a mais de uma entre `Information Item`, `Software Item` e `Document`. | Contradição de classificação |

### Bloco R7 — Invariantes estruturais UFO (meta-regras)
| ID | Invariante estrutural | Exemplo de violação no ReqON |
|---|---|---|
| **R7a** | Um `«kind»` não pode ser supertipo de outro `«kind»`. | "`Stakeholder` (kind) é supertipo de `Requirement` (kind)". |
| **R7b** | Um `«subkind»` deve ter exatamente um provedor de identidade (`«kind»`/`«collective»`) como ancestral. | "`Functional Requirement` (subkind) não tem `Requirement` (kind) como ancestral". |
| **R7c** | Tipo anti-rígido (`«role»`, `«phase»`) não pode ser supertipo de tipo rígido. | "`Requirements Engineer` (role) é supertipo de `Stakeholder` (kind)". |
| **R7d** | Um `«role»` depende de condição relacional (anti-rigidez relacional). | "`Requirements Stakeholder` existe sem vínculo com `Stakeholder` ou sem `got from`/`interested in`". |
| **R7e** | Especializações da mesma partição disjunta não podem sobrepor-se numa instância. | "`Simple Artifact` e `Composite Artifact` na mesma instância; `Information Item` e `Document` na mesma instância" (reforça R3/R8). |

---

## O que o sistema detecta e o que não detecta

### Detecta (contradições ontológicas codificadas em axiomas do ReqON / metamodelo UFO)
1. **Contradições de disjunção (R3, R8, R7e):** afirmar que uma instância pertence a duas classes mutuamente exclusivas.
2. **Contradições de completude:** afirmar que uma instância de um supertipo não pertence a nenhuma das subclasses de um conjunto `{complete}`.
3. **Contradições de cardinalidade (R4, R6):** violar mínimo ou máximo de uma relação.
4. **Omissões de participante ou vínculo obrigatório (R1, R2, R4, R5, R6):** user story que não menciona entidade/relação exigida por cardinalidade mínima ≥ 1.
5. **Contradições estruturais UFO (R7a–R7e):** violação de regras de rigidez, identidade, anti-rigidez relacional e partição.

### Não detecta (fora do escopo das restrições extraídas)
1. **Classificação semântica fina de domínio:** distinguir requisitos de usabilidade de requisitos funcionais quando o ReqON não codifica axioma ligando os dois.
2. **Contradições entre múltiplas histórias:** o pipeline audita histórias individuais; consistência global do conjunto exigiria raciocinador sobre o conjunto.
3. **Contradições dependentes de conhecimento externo ao modelo:** regras de negócio não formalizadas no ReqON.

> Alinhado ao achado de *When Axioms Become Tools* (ONTOBRAS 2026): compromissos ontológicos capacitam a LLM para verificações estruturais e lógicas, mas não substituem revisão semântica de domínio.

---
## Pipeline e estrutura do repositório
1. Extração de restrições (`scripts/extract_constraints.py`) → `data/restricoes.json` (12 regras) + `data/restricoes_full.json` (33 relações)
2. Prompts baseline e augmented (`prompts/baseline.txt`, `prompts/augmented.txt`)
3. Dataset de user stories com ground truth (`data/user_stories.json`)
4. Execução (`scripts/run_audit.py`) → `data/results/results_raw.json`
5. Avaliação (`scripts/evaluate.py`) → `data/results/metrics.json`
---
## Setup experimental

- **Modelo Utilizado:** `gemini-3.5-flash-lite` (Google AI Studio, endpoint `v1beta/models/{model}:generateContent`).
- **Motivo da escolha:** `gemini-2.0-flash` foi descontinuado (HTTP 404); `gemini-3.8-flash` apresentou HTTP 503 recorrente durante os testes; `gemini-3.5-flash-lite` respondeu de forma estável (2 retries recuperaram 503 durante o run).
- **Decodificação:** `temperature=0.0` e `responseMimeType="application/json"` — saída JSON estrita e determinística.
- **Retry:** backoff de `[2, 5, 10, 20]` s para HTTP 503/429/500 e erros de rede; máx. 4 tentativas.
- **Delay entre chamadas:** 4,5 s (free tier ≈ 15 RPM).
- **Reprodutibilidade:** `scripts/run_audit.py` faz resume automático via `results_raw.json`; registra `model`, `timestamp`, `tokens` e `raw_response` de cada chamada.

### Configuração local (`.env`, fora do git)
```
GEMINI_API_KEY=<sua_chave>
GEMINI_MODEL=gemini-3.5-flash-lite
```
`.env` está no `.gitignore` (padrão `*.env`).

---

## Dataset de user stories

`data/user_stories.json` contém **15 histórias** balanceadas em 4 categorias, cada uma com *ground truth* explícito:

| Categoria | IDs | Descrição |
|---|---|---|
| `valida` | US-01..04 | Atendem todas as restrições. |
| `omissao` | US-05..08 | Falta entidade/vínculo obrigatório (`R1`, `R2`, `R5`, `R6`). |
| `contradicao` | US-09..12 | Contradições de cardinalidade (`R4`, `R6`) e disjunção (`R3`, `R8`). |
| `estrutural_ufo` | US-13..15 | Violações de invariantes UFO (`R7a`, `R7c`, `R7d`). |

**Nota sobre US-10:** o *ground truth* aceita tanto `R3` quanto `R8` (sobreposição transitiva das duas partições do ReqON); registrado em `ground_truth.restricoes_aceitas`.

---

## Resultados preliminares

Execução em 15/12/2026: **30 chamadas** (15 histórias × 2 condições), **30/30 `parse_ok`**, **0 erros**. Retry recuperou dois HTTP 503 sem perda.

### Custo em tokens
| Condição | Total | Média/chamada | Razão |
|---|---:|---:|---:|
| Baseline | 7.755 | 517 | 1,00× |
| Augmented | 25.418 | 1.694 | **3,28×** |

### Desempenho (por história, contra ground truth)
| Métrica | Baseline | Augmented |
|---|---:|---:|
| Acurácia de `status` (15) | 7/15 (46,7%) | **15/15 (100%)** |
| Acurácia de `restricao_violada` (11 casos de violação) | 0/11 (0%) | **11/11 (100%)** |
| Acerto estrito (`status` + restrição) | 0/15 | **15/15** |

### Observações
- **Baseline acertou 3/11 violações de status** (US-10, US-13, US-14) — casos em que a contradição é semanticamente evidente sem ontologia — mas **nunca identificou a restrição** (`restricao_violada=null` em todas).
- **Augmented acertou 15/15**, incluindo as invariantes estruturais UFO mais difíceis (`R7a`, `R7c`, `R7d`): o bloco de restrições explícito no prompt transforma o raciocínio ontológico em *matching* estruturado, tornando a tarefa acessível a um modelo *lite*.
- **Decodificação estrita afeta o baseline:** no piloto manual (chat livre), o baseline detectou US-05 como `omissao`; com `responseMimeType=json` e `temperature=0.0`, tornou-se mais conservador e marcou `valido`. Esse efeito amplia a diferença observada frente ao augmented e será discutido no relatório.

---

## Como reproduzir

```bash
# 1) Configurar credenciais (.env não versionado)
cat > .env <<'EOF'
GEMINI_API_KEY=<sua_chave>
GEMINI_MODEL=gemini-3.5-flash-lite
EOF

# 2) Extrair restrições do ReqON
python3 scripts/extract_constraints.py

# 3) Montar bloco de restrições (opcional; run_audit faz isso internamente)
python3 scripts/build_restrictions_block.py

# 4) Executar auditoria (30 chamadas, resume automático)
python3 scripts/run_audit.py

# 5) Avaliar (Dia 5 — pendente)
python3 scripts/evaluate.py
```

---

## Estrutura do repositório

```
Onto/
├── README.md
├── .gitignore
├── data/
│   ├── ontologia/duarte2018reqon/     # ReqON (json, ttl, metadata)
│   ├── restricoes.json                # 12 regras curadas (R1–R6, R7a–R7e, R8)
│   ├── restricoes_full.json           # 33 relações canônicas do ReqON
│   ├── estereotipos_reqon.json        # 16 classes-âncora com estereótipos do artigo
│   ├── user_stories.json              # 15 histórias com ground truth
│   ├── restrictions_block.txt         # bloco pronto para {restrictions_block}
│   └── results/
│       └── results_raw.json           # 30 entradas (baseline + augmented)
├── scripts/
│   ├── extract_constraints.py         # extração de restrições
│   ├── build_restrictions_block.py    # formata {restrictions_block}
│   └── run_audit.py                   # execução via Gemini API
├── prompts/
│   ├── baseline.txt
│   └── augmented.txt
└── report/                            # (a criar no Dia 6)
```