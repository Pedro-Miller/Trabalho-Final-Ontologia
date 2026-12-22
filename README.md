# Auditoria de User Stories com Apoio de Ontologias Fundamentadas em UFO

[Relatório final em Word](report/Relatorio_Final_Ontologias_LLMs.docx)

| Experimento | Implementação | Desenho | Artefatos |
|---|---|---|---|
| 1 · Viabilidade | Regras redigidas manualmente, commit `f699ba4` | 15 histórias, duas condições, 30 respostas | [Casos](data/user_stories.json) · [respostas](data/results/results_raw.json) · [métricas](data/results/metrics.json) |
| 2 · Ampliação | Geração das multiplicidades a partir do ReqON | 24 histórias, duas condições, 48 respostas | [Entradas e resultados](runs/v2) |
| 3 · Comparação controlada | Mesmo auditor, quatro formas de apresentar o contexto | 24 histórias, 96 decisões. A e C vêm do experimento 2. B e D acrescentam 48 respostas | [Consultas e respostas adicionais](runs/v3) · [métricas das quatro condições](runs/v3/metrics.json) |

Para verificar os testes e recalcular as métricas da entrega localmente (sem chave de API), execute `python -m unittest discover -s tests -v`, `python scripts/controlled.py check`, `python scripts/evaluate.py --run-dir runs/v2` e `python scripts/controlled.py evaluate`. Os scripts de coleta (`run_audit.py` e `controlled.py run`) são necessários apenas para novas consultas à API.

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
- `data/restricoes.json`: **12 regras** (R1, R2, R4, R5 e R6 com verbos curados e limites gerados nas duas direções, R3 e R8 extraídas de `GeneralizationSet`, e R7a–R7e meta-regras do metamodelo UFO);
- `data/restricoes_full.json`: catálogo com **41 relações canônicas** (todas com exatamente 2 pontas válidas);
- `data/estereotipos_reqon.json`: entrada manual com os estereótipos UFO das 16 classes-âncora (do artigo).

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
| **R7d** | O exercício de um papel depende de uma condição relacional. | Um papel declarado independente de toda relação. |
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
4. Dataset de referência com ground truth (`data/user_stories.json`, 15 casos) e dataset estendido (`data/user_stories_extended.json`, 24 casos cobrindo também `R7b`, `R7e`, `R5` inversa e caso adversarial em português natural)
5. Execução (`scripts/run_audit.py`) → `runs/v2/manifest.json` e `runs/v2/results_raw.json`
6. Avaliação (`scripts/evaluate.py --run-dir runs/v2`) → `runs/v2/metrics.json`
7. Comparação controlada (`scripts/controlled.py`) → `runs/v3/manifest.json`, `runs/v3/results_raw.json` e `runs/v3/metrics.json`
8. Auditoria interativa (`scripts/chat_audit.py`) → `data/results/chat_logs/`
9. Relatório final consolidado → `report/Relatorio_Final_Ontologias_LLMs.docx`

---

## Setup experimental

- **Modelo utilizado:** `gemini-3.5-flash-lite` (Google AI Studio, endpoint `v1beta/models/{model}:generateContent`).
- **Motivo da escolha:** `gemini-2.0-flash` foi descontinuado (HTTP 404); `gemini-3.8-flash` apresentou HTTP 503 recorrente durante os testes; `gemini-3.5-flash-lite` respondeu de forma estável (2 retries recuperaram HTTP 503 durante o run de referência).
- **Decodificação:** `temperature=0.0` e `responseMimeType="application/json"` — solicitação de JSON com baixa variabilidade, sem garantia de determinismo.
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
- **Dataset estendido** — US-15 isola a dependência relacional. US-16 a US-19 cobrem identidade, disjunção, interesse inverso e paráfrase. US-20 a US-24 testam negação, opcionalidade, cobertura e um papel válido.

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
| Identificação de `restricao_violada` (11 violações) | Não aplicável | **11/11 (100,0%)** |
| Acerto estrito (`status` + `restricao_violada`, 15) | Não aplicável | **15/15 (100,0%)** |
| Acurácia balanceada de status | 63,6% | 100% |
| Entidade nos quatro casos de omissão | 0/4 | 4/4 |
| Acurácia de `tipo_erro` (15) | 7/15 (46,7%) | **14/15 (93,3%)** |
| Acurácia de `entidade_faltante` (15) | 11/15 (73,3%) | **14/15 (93,3%)** |

*(Em `US-15`, a divergência de `tipo_erro` no `augmented` — `omissao` vs. `contradicao` — decorreu da definição original em `prompts/augmented.txt`, que classificava `R7d` como `omissao`; o prompt foi ajustado após a revisão.)*

---

## Como reproduzir

```bash
# Verificação local em Python 3.10+, sem chave
python scripts/extract_constraints.py
python scripts/build_restrictions_block.py
python scripts/run_audit.py --dry-run
python -m unittest discover -s tests -v

# Reavaliar o experimento inicial
python scripts/evaluate.py

# Nova rodada com credenciais configuradas (48 chamadas planejadas)
python scripts/run_audit.py --dataset data/user_stories_extended.json --run-dir runs/v2
python scripts/evaluate.py --run-dir runs/v2

# Chat opcional
python scripts/chat_audit.py US-05
```

A reavaliação histórica grava em `runs/reference/metrics.json`. O manifesto das novas rodadas congela histórias, gabaritos, modelo, parâmetros e prompts renderizados. Somente o texto da história entra no prompt de cada caso. Para trocar a configuração, escolha outra pasta. Uma execução parcial pode ser retomada com o mesmo comando. Os registros finais de v2 e v3 acompanham a entrega.

---

## Comparação controlada

A terceira rodada combina A (sem regras) e C (regras bidirecionais) de runs/v2 com B (regras simples) e D (regras bidirecionais com exemplos) de runs/v3. A condição B adapta cinco frases de f699ba4. Mantém a informação sobre derivação de R2 e o interesse inverso de R5. As outras sete regras são idênticas às de C. Os três exemplos de D usam uma biblioteca e os identificadores fictícios X1 e X2.

A partir da raiz do projeto, com a rodada v2 completa:

```bash
python scripts/controlled.py check
python scripts/controlled.py run       # opcional (requer GEMINI_API_KEY em .env)
python scripts/controlled.py evaluate
```

O primeiro comando compara as histórias, os parâmetros e todos os prompts de A e C. O segundo usa a API para os pares pendentes de B e D, alternando a ordem por história. O terceiro é local e recalcula `runs/v3/metrics.json`.

Cada pasta publicada (`runs/v2` e `runs/v3`) inclui o manifesto, as respostas finais e as métricas. Para testar outra configuração, use uma nova pasta de execução.

### Oportunidades técnicas e consumo de tokens

Nas 24 histórias, B usou 21.684 tokens e C usou 23.374. As regras simples pouparam 1.690 tokens (7,2%) e as duas condições acertaram 17 histórias, detectaram as 16 violações e geraram sete falsos positivos. A economia observada inclui 576 tokens de entrada e 1.114 de saída. B e C discordaram em US-02 e US-03.

Em D, acrescentar três exemplos à entrada de C custou 6.744 tokens de entrada adicionais, ou 281 por história. Os falsos positivos caíram de sete para quatro, mas duas omissões passaram despercebidas. Para reduzir o consumo preservando essa capacidade de reconhecer histórias válidas, propomos testar os mesmos três exemplos da biblioteca em formato abreviado. Cada exemplo pode ocupar uma linha com a evidência textual, o veredito, o tipo de erro e a regra. A descrição dos cinco campos do JSON fica uma única vez nas instruções gerais.

Além disso, a inspeção qualitativa de `runs/v2` e `runs/v3` aponta duas melhorias diretas para uma eventual rodada `v4`:
1. **Inverter a ordem dos campos no JSON (`justificativa` antes de `status`):** como o modelo não gera *thinking tokens* (`thoughts=0`), emitir `status` primeiro força o veredito antes da análise (observado em `US-03` e `US-19` na condição C, em que a justificativa conclui `valido` após registrar `violacao`).
2. **Esclarecer a redação de `R7c`:** substituir a ambiguidade *"a rigidez do subtipo deve ser compatível com a do supertipo"* por formulação explícita de que um tipo anti-rígido (`role`/`phase`) **pode** especializar um tipo rígido (`kind`), proibindo apenas a inversão (anti-rígido como supertipo de rígido), o que atacaria diretamente o falso positivo unânime em `US-24`.

Para medir o efeito dessas alterações, reutilizar as respostas existentes como referência e executar somente a nova condição nas mesmas 24 histórias, com o mesmo modelo, regras e parâmetros, comparando entrada/saída, falsos positivos, omissões e matriz de confusão completa.

## Estrutura do repositório

```
Trabalho-Final-Ontologia/
├── README.md
├── REVISAO.md
├── requirements.txt
├── .env.example
├── .gitignore
├── data/
│   ├── ontologia/duarte2018reqon/     # ReqON (ontology.json, ontology.ttl, metadata.yaml)
│   ├── restricoes.json                # 12 regras (R1–R6, R7a–R7e, R8)
│   ├── restricoes_full.json           # 41 relações canônicas do ReqON
│   ├── estereotipos_reqon.json        # 16 classes-âncora com estereótipos do artigo
│   ├── user_stories.json              # 15 histórias da rodada inicial (ground truth)
│   ├── user_stories_extended.json     # 24 histórias das rodadas v2 e v3
│   ├── restrictions_block.txt         # bloco pronto para {restrictions_block}
│   └── results/                       # artefatos da rodada inicial (15 histórias)
│       ├── results_raw.json           # 30 entradas (execução de referência 15/12/2026)
│       ├── metrics.json               # métricas formais da rodada inicial
│       ├── qualitative_analysis.md    # análise qualitativa da rodada inicial
│       └── interactive_audit.md       # síntese da auditoria interativa
├── runs/
│   ├── v2/                            # rodada 2 (24 histórias: A baseline e C augmented)
│   │   ├── manifest.json
│   │   ├── results_raw.json
│   │   └── metrics.json
│   └── v3/                            # rodada 3 (24 histórias: B simple e D examples)
│       ├── manifest.json
│       ├── results_raw.json
│       └── metrics.json
├── prompts/
│   ├── baseline.txt                   # condição A (sem regras)
│   ├── augmented.txt                  # condição C (regras bidirecionais geradas do modelo)
│   ├── simple_controlled.txt          # variante curta de R1/R2/R4/R5/R6 (condição B)
│   └── examples_controlled.txt        # 3 exemplos didáticos de outro domínio (condição D)
├── scripts/
│   ├── extract_constraints.py         # extração dinâmica e validação contra ontology.json
│   ├── build_restrictions_block.py    # formata {restrictions_block} (módulo reutilizável)
│   ├── run_audit.py                   # execução via Gemini API (manifesto + validação de schema)
│   ├── controlled.py                  # desenho pareado de 4 condições (check/run/evaluate)
│   ├── evaluate.py                    # cálculo formal de métricas e matriz de confusão
│   ├── analyze_errors.py              # análise qualitativa da rodada inicial (15 histórias)
│   └── chat_audit.py                  # auditoria interativa multi-turno (/test, /save)
├── tests/
│   ├── test_pipeline.py               # testes de mutação, limites, retomada e referência
│   └── test_controlled.py             # testes de invariantes do desenho pareado A/B/C/D
└── report/
    └── Relatorio_Final_Ontologias_LLMs.docx
```
