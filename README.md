# Auditoria de User Stories com Apoio de Ontologias Fundamentadas em UFO

## Sumário
- [Ontologia reutilizada](#ontologia-reutilizada)
- [Estereótipos recuperados do artigo](#estereótipos-recuperados-do-artigo)
- [Restrições extraídas (R1–R6, R7a–R7e, R8)](#restrições-extraídas-r1r6-r7ar7e-r8)
- [O que o sistema detecta e o que não detecta](#o-que-o-sistema-detecta-e-o-que-não-detecta)
- [Pipeline](#pipeline)
- [Setup experimental](#setup-experimental)
- [Dataset de user stories](#dataset-de-user-stories)
- [Resultados da execução de referência](#resultados-da-execução-de-referência)
- [Como reproduzir](#como-reproduzir)
- [Estrutura do repositório](#estrutura-do-repositório)

---

## Ontologia reutilizada
- **Modelo:** ReqON (Requirements Engineering Ontology) — pacote canônico `/ReqON` e subpacotes (`/ReqON/UFO-C`, `/ReqON/UFO-A`, `/ReqON/UFO-B`, `/ReqON/RSRO`, `/ReqON/GORO`)
- **Fonte/URL:** https://github.com/OntoUML/ontouml-models/tree/master/models/duarte2018reqon
- **Artigo de referência:** Duarte et al. (2018), *Ontological Foundations for Software Requirements with a Focus on Requirements at Runtime*, Applied Ontology, DOI 10.3233/AO-180197.
- **Data de acesso:** 14/12/2026
- **Arquivos salvos em:** `data/ontologia/duarte2018reqon/` (`ontology.json`, `ontology.ttl`, `metadata.yaml`)
- **Observação técnica:** `ontology.ttl` é uma serialização no vocabulário do metamodelo `ontouml:` (incluindo posições gráficas de diagrama), não OWL/gUFO. Por isso, o pipeline consome `ontology.json`.
- **Justificativa:** Modelo oficial do OntoUML/UFO Catalog, fundamentado em UFO, voltado à Engenharia de Requisitos. Atende à diretriz de não modelar do zero.

---

## Estereótipos recuperados do artigo

O serializador JSON do OntoUML/UFO Catalog gravou `stereotype: null` em todas as **57 classes** do ReqON. Os estereótipos UFO das **16 classes-âncora** foram recuperados da especificação textual e das figuras do artigo (Duarte et al., 2018, Seções 4.4, 5 e 6) e armazenados em `data/estereotipos_reqon.json`. O script `scripts/extract_constraints.py` valida ativamente os 16 IDs contra `ontology.json`.

Exemplos: `Requirement` («kind», subtipo de `Goal`); `Functional Requirement` e `Non-functional Requirement` («subkind» de `Requirement`); `Requirements Engineer` e `Requirements Stakeholder` («role» de `Stakeholder`); `Artifact` («kind»), com partições `{disjoint, complete}` entre `Simple Artifact` e `Composite Artifact`, e `{disjoint, incomplete}` entre `Information Item`, `Software Item` e `Document`.

---

## Restrições extraídas do ReqON (R1–R6, R7a–R7e, R8)

O script `scripts/extract_constraints.py` percorre `ontology.json` (pacote `/ReqON` e subpacotes `/ReqON/UFO-C`, `/ReqON/UFO-A`, `/ReqON/UFO-B`, `/ReqON/RSRO`, `/ReqON/GORO`), resolve nomes/IDs, lê dinamicamente cardinalidades/`aggregationKind`/`isDerived` e gera:
- `data/restricoes.json`: **12 regras** (R1–R6 curadas com metadados lidos do JSON, R3 e R8 extraídas de `GeneralizationSet`, e R7a–R7e meta-regras do metamodelo UFO);
- `data/restricoes_full.json`: catálogo com **41 relações canônicas** (todas com exatamente 2 pontas válidas);
- `data/estereotipos_reqon.json`: mapeamento de estereótipos UFO das 16 classes-âncora (do artigo).

### Regras de cardinalidade e obrigatoriedade
| ID | Classe / Relação ReqON | Regra em Linguagem Natural | Tipo de Erro Alvo |
|---|---|---|---|
| **R1** | `responsible for` (`HKY9aX6GAqACBBUT`) | Todo `Requirement Document` deve ter pelo menos 1 `Requirements Engineer` responsável. | Omissão |
| **R2** | `got from` (`H1.daX6GAqACBBSb`, *derivada*) | Todo `Requirement` deve ser obtido de pelo menos 1 `Requirements Stakeholder` (relação derivada). | Omissão |
| **R4** | `describes` (`HA9CSX6GAqACBBMS`) | Todo `Requirement Artifact` deve descrever exatamente 1 `Requirement` (nem 0, nem 2+). | Omissão / Contradição |
| **R5** | `interested in` (`WgDdaX6GAqACBBTD`) | Todo `Requirement Artifact` deve ter pelo menos 1 `Requirements Stakeholder` interessado, e todo `Requirements Stakeholder` deve demonstrar interesse em pelo menos 1 `Requirement Artifact`. | Omissão |
| **R6** | Relação `m9btaX6GAqACBBQd` (`SHARED`) | Todo `Requirement Document` contém pelo menos 1 `Requirement Artifact`; e um `Requirement Artifact` pertence a no máximo 1 `Requirement Document`. | Omissão / Contradição |

### Regras de disjunção e completude (extraídas de `GeneralizationSet`)
| ID | GeneralizationSet / Classes | Regra em Linguagem Natural | Tipo de Erro Alvo |
|---|---|---|---|
| **R3** | `:mereological structure {disjoint, complete}` — `Simple Artifact` × `Composite Artifact` | `Requirement Artifact` (herda de `Simple Artifact`) e `Requirement Document` (herda de `Composite Artifact`) são disjuntos; uma entidade não pode ser ambos. | Contradição de classificação |
| **R8** | `:nature {disjoint, incomplete}` — `Information Item`, `Software Item`, `Document` | Uma instância não pode pertencer simultaneamente a mais de uma entre `Information Item`, `Software Item` e `Document`. | Contradição de classificação |

### Bloco R7 — Invariantes estruturais UFO (meta-regras)
| ID | Invariante estrutural | Exemplo de violação no ReqON |
|---|---|---|
| **R7a** | Um `«kind»` não pode ser supertipo de outro `«kind»`. | "`Stakeholder` (kind) é supertipo de `Requirement` (kind)". |
| **R7b** | Um `«subkind»` deve ter exatamente um provedor de identidade (`«kind»`/`«collective»`) como ancestral. | "`Functional Requirement` (subkind) não tem `Requirement` (kind) como ancestral". |
| **R7c** | Tipo anti-rígido (`«role»`, `«phase»`) não pode ser supertipo de tipo rígido. | "`Requirements Engineer` (role) é supertipo de `Stakeholder` (kind)". |
| **R7d** | Um `«role»` especializa um supertipo rígido e depende de relação fundante (anti-rigidez relacional). | "`Requirements Stakeholder` existe sem participar de `got from`, `interested in` ou de intenções/crenças elicitadas". |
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

---

## Pipeline
1. Extração de restrições (`scripts/extract_constraints.py`) → `data/restricoes.json` (12 regras) + `data/restricoes_full.json` (41 relações canônicas)
2. Montagem do bloco de restrições (`scripts/build_restrictions_block.py`) → `data/restrictions_block.txt`
3. Prompts baseline e augmented (`prompts/baseline.txt`, `prompts/augmented.txt`)
4. Dataset de referência com ground truth (`data/user_stories.json`, 15 casos) e dataset estendido (`data/user_stories_extended.json`, 19 casos cobrindo também `R7b`, `R7e`, `R5` inversa e caso adversarial em português natural)
5. Execução (`scripts/run_audit.py`) → `data/results/results_raw.json` (com header `x-goog-api-key`, validação de schema JSON, latência e contagem de tentativas)
6. Avaliação formal (`scripts/evaluate.py`) → `data/results/metrics.json`
7. Análise qualitativa (`scripts/analyze_errors.py`) → `data/results/qualitative_analysis.md`
8. Geração de figuras (`scripts/generate_figures.py`) → `report/figures/*.png`
9. Geração do relatório DOCX (`scripts/build_report_docx.py`) → `report/Relatorio_Auditoria_User_Stories_UFO.docx`
10. Auditoria interativa (`scripts/chat_audit.py`) → `data/results/chat_logs/`

---

## Setup experimental

- **Modelo utilizado:** `gemini-3.5-flash-lite` (Google AI Studio, endpoint `v1beta/models/{model}:generateContent`).
- **Motivo da escolha:** `gemini-2.0-flash` foi descontinuado (HTTP 404); `gemini-3.8-flash` apresentou HTTP 503 recorrente durante os testes; `gemini-3.5-flash-lite` respondeu de forma estável (2 retries recuperaram HTTP 503 durante o run de referência).
- **Decodificação:** `temperature=0.0` e `responseMimeType="application/json"` — saída JSON estrita e determinística.
- **Retry:** backoff de `[2, 5, 10, 20]` s para HTTP 503/429/500 e erros de rede; **1 tentativa inicial + até 4 retries (máx. 5 tentativas por chamada)**.
- **Delay entre chamadas:** 4,5 s (free tier ≈ 15 RPM), sem espera após a última chamada.
- **Reprodutibilidade e segurança:** `scripts/run_audit.py` faz resume automático via `results_raw.json`, envia a chave pelo header `x-goog-api-key`, valida o schema JSON e não sobrescreve arquivos corrompidos.

### Configuração local (`.env`, fora do git)
Copie `.env.example` para `.env` e preencha sua chave:
```bash
GEMINI_API_KEY=<sua_chave_google_ai_studio>
GEMINI_MODEL=gemini-3.5-flash-lite
```
`.env` está no `.gitignore` (padrão `*.env`).

---

## Dataset de user stories

`data/user_stories.json` contém **15 histórias sintéticas** balanceadas em 4 categorias (13 ABox e 2 TBox — `US-13`/`US-14`), cada uma com *ground truth* explícito (mantido inalterado para preservar a reprodutibilidade de `results_raw.json`):

| Categoria | IDs | Descrição |
|---|---|---|
| `valida` | US-01..04 | Atendem todas as restrições. |
| `omissao` | US-05..08 | Falta entidade/vínculo obrigatório (`R1`, `R2`, `R5`, `R6`). |
| `contradicao` | US-09..12 | Contradições de cardinalidade (`R4`, `R6`) e disjunção (`R3`, `R8`). |
| `estrutural_ufo` | US-13..15 | Violações de invariantes UFO (`R7a`, `R7c`, `R7d`). |

- **Nota sobre `US-10`:** viola simultaneamente `R3` e `R8` por herança direta dos dois eixos; o *ground truth* aceita ambos em `ground_truth.restricoes_aceitas`.
- **Dataset estendido (`data/user_stories_extended.json`):** adiciona `US-16` (`R7b`), `US-17` (`R7e`), `US-18` (`R5` inversa) e `US-19` (caso válido parafraseado/adversarial), além de refinar a redação de `US-15` conforme a revisão ontológica de `R7d`.

---

## Resultados da execução de referência

Execução em 15/12/2026: **30 chamadas** (15 histórias × 2 condições), **30/30 `parse_ok`**, **0 erros**.

### Custo em tokens
| Condição | Entrada (prompt) | Saída (resposta) | Total | Média/chamada | Razão |
|---|---:|---:|---:|---:|---:|
| Baseline | 6.651 | 1.104 | 7.755 | 517,0 | 1,00× |
| Augmented | 23.886 | 1.532 | 25.418 | 1.694,5 | **3,28×** |

### Desempenho (por história, contra ground truth)
| Métrica | Baseline | Augmented |
|---|---:|---:|
| Acurácia de `status` (15) | 7/15 (46,7%) | **15/15 (100,0%)** |
| Identificação de `restricao_violada` (11 violações) | 0/11 (0,0% — *por design*) | **11/11 (100,0%)** |
| Acerto estrito (`status` + `restricao_violada`, 15) | 4/15 (26,7%) | **15/15 (100,0%)** |
| Acurácia de `tipo_erro` (15) | 7/15 (46,7%) | **14/15 (93,3%)** |
| Acurácia de `entidade_faltante` (15) | 11/15 (73,3%) | **14/15 (93,3%)** |

*(Em `US-15`, a divergência de `tipo_erro` no `augmented` — `omissao` vs. `contradicao` — decorreu da definição original em `prompts/augmented.txt`, que classificava `R7d` como `omissao`; o prompt foi ajustado após a revisão.)*

---

## Como reproduzir

```bash
# 0) Instalar dependências opcionais (para figuras e DOCX)
pip install -r requirements.txt

# 1) Configurar credenciais (.env não versionado)
cp .env.example .env

# 2) Extrair restrições do ReqON (41 relações canônicas + 12 regras)
python scripts/extract_constraints.py

# 3) Montar bloco de restrições (opcional; run_audit importa internamente)
python scripts/build_restrictions_block.py

# 4) Executar auditoria (30 chamadas, resume automático) — exige GEMINI_API_KEY
python scripts/run_audit.py

# 5) Avaliar métricas formais
python scripts/evaluate.py

# 6) Gerar análise qualitativa
python scripts/analyze_errors.py

# 7) Gerar figuras e relatório final em DOCX
python scripts/generate_figures.py
python scripts/build_report_docx.py

# 8) Auditoria interativa (opcional — exige GEMINI_API_KEY)
python scripts/chat_audit.py US-05
```

---

## Estrutura do repositório

```
Trabalho-Final-Ontologia/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── data/
│   ├── ontologia/duarte2018reqon/     # ReqON (ontology.json, ontology.ttl, metadata.yaml)
│   ├── restricoes.json                # 12 regras (R1–R6, R7a–R7e, R8)
│   ├── restricoes_full.json           # 41 relações canônicas do ReqON
│   ├── estereotipos_reqon.json        # 16 classes-âncora com estereótipos do artigo
│   ├── user_stories.json              # 15 histórias de referência (ground truth)
│   ├── user_stories_extended.json     # 19 histórias (inclui R7b, R7e, R5 inversa e caso adversarial)
│   ├── restrictions_block.txt         # bloco pronto para {restrictions_block}
│   └── results/
│       ├── results_raw.json           # 30 entradas (execução de referência 15/12/2026)
│       ├── metrics.json               # métricas formais consolidadas
│       ├── qualitative_analysis.md    # análise qualitativa dos erros e divergências
│       ├── interactive_audit.md       # síntese da auditoria interativa
│       └── chat_logs/                 # logs JSON de novas sessões interativas
├── scripts/
│   ├── extract_constraints.py         # extração e validação contra ontology.json
│   ├── build_restrictions_block.py    # formata {restrictions_block} (módulo reutilizável)
│   ├── run_audit.py                   # execução via Gemini API (com validação de schema)
│   ├── evaluate.py                    # cálculo formal de métricas e matriz de confusão
│   ├── analyze_errors.py              # geração da análise qualitativa
│   ├── chat_audit.py                  # auditoria interativa multi-turno (/test, /save)
│   ├── generate_figures.py            # figuras 300 DPI em português
│   └── build_report_docx.py           # geração do relatório final em .docx
├── prompts/
│   ├── baseline.txt
│   └── augmented.txt
└── report/
    ├── figures/
    │   ├── fig1_tokens.png
    │   └── fig2_status_by_category.png
    └── Relatorio_Auditoria_User_Stories_UFO.docx
```
