# Auditoria de User Stories com Apoio de Ontologias Fundamentadas em UFO

## Ontologia reutilizada
- **Modelo:** ReqON (Requirements Engineering Ontology) — pacote canônico `/ReqON` (+ `/ReqON/UFO-C`)
- **Fonte/URL:** https://github.com/OntoUML/ontouml-models/tree/master/models/duarte2018reqon
- **Data de acesso:** 14/12/2025
- **Arquivos salvos em:** `data/ontologia/duarte2018reqon/` (`ontology.json`, `ontology.ttl`, `metadata.yaml`)
- **Justificativa:** Modelo oficial do OntoUML/UFO Catalog, fundamentado em UFO, voltado à Engenharia de Requisitos (DOI: 10.3233/AO-180197). Atende à diretriz de não modelar do zero.

---

## Restrições extraídas do ReqON (R1–R8)

O script `scripts/extract_constraints.py` percorre `ontology.json` (pacote canônico `/ReqON`), resolve nomes/IDs e gera:
- `data/restricoes.json`: 8 regras curadas (R1–R8) usadas nos prompts da LLM;
- `data/restricoes_full.json`: catálogo com 33 relações canônicas do ReqON (rastreabilidade).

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
| **R3** | `:mereological structure {disjoint, complete}` — `Simple Artifact` × `Composite Artifact` | `Requirement Artifact` (herda de `Simple Artifact`) e `Requirement Document` (herda de `Composite Artifact`) são disjuntos; uma entidade não pode ser ambos. | Contradição de classificação |
| **R8** | `:nature {disjoint, incomplete}` — `Information Item`, `Software Item`, `Document` | Uma instância não pode pertencer simultaneamente a mais de uma entre `Information Item`, `Software Item` e `Document`. | Contradição de classificação |

### Regras estruturais UFO (meta-regras de validação)
| ID | Princípio UFO | Aplicação no ReqON | Tipo de Erro Alvo |
|---|---|---|---|
| **R7** | `subkind` não pode ser pai de `kind`; especializações respeitam rigidez e identidade | Ex.: `Requirements Engineer` (`role`/`subkind`) especializa `Stakeholder`; `Functional Requirement` especializa `Requirement`. | Contradição estrutural |

---

## O que o sistema detecta e o que não detecta

### Detecta (contradições ontológicas codificadas em axiomas do ReqON / metamodelo UFO)
1. **Contradições de disjunção (R3, R8):** afirmar que uma instância pertence a duas classes mutuamente exclusivas (ex.: `Requirement Artifact` e `Requirement Document` simultaneamente; `Information Item`, `Software Item` e `Document` em conflito).
2. **Contradições de completude:** afirmar que uma instância de um supertipo não pertence a nenhuma das subclasses de um conjunto `{complete}`.
3. **Contradições de cardinalidade (R4, R6):** violar mínimo ou máximo de uma relação (ex.: `describes` com 0 ou 2+ `Requirement`; `Requirement Artifact` contido em 2 `Requirement Document`).
4. **Omissões de participante ou vínculo obrigatório (R1, R2, R4, R5, R6):** user story que não menciona entidade/relação exigida por cardinalidade mínima ≥ 1 (ex.: sem `Requirements Engineer`, sem `Requirements Stakeholder`, sem `Requirement Artifact` no documento).
5. **Contradições estruturais de especialização UFO (R7):** violação de regras de rigidez, identidade e hierarquia de estereótipos (ex.: `subkind` como pai de `kind`, inversão de herança).

### Não detecta (fora do escopo das restrições extraídas)
1. **Classificação semântica fina de domínio:** distinguir requisitos de usabilidade de requisitos funcionais quando o ReqON não codifica axioma ligando os dois.
2. **Contradições entre múltiplas histórias:** o pipeline audita histórias individuais; consistência global do conjunto exigiria raciocinador sobre o conjunto.
3. **Contradições dependentes de conhecimento externo ao modelo:** regras de negócio não formalizadas no ReqON.

> Alinhado ao achado de *When Axioms Become Tools* (ONTOBRAS 2026): compromissos ontológicos capacitam a LLM para verificações estruturais e lógicas, mas não substituem revisão semântica de domínio.

---

## Pipeline e estrutura do repositório
1. Extração de restrições (`scripts/extract_constraints.py`) → `data/restricoes.json` (R1–R8) + `data/restricoes_full.json` (33 relações)
2. Prompts baseline e augmented (`prompts/baseline.txt`, `prompts/augmented.txt`)
3. Dataset de user stories com ground truth (`data/user_stories.json`)
4. Execução (`scripts/run_audit.py`) → `data/results/results_raw.json`
5. Avaliação (`scripts/evaluate.py`) → `data/results/metrics.json`