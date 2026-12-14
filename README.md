# Auditoria de User Stories com Apoio de Ontologias Fundamentadas em UFO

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

Exemplos: `Requirement` (`«kind»`, subtipo de `Goal`); `Functional Requirement` e `Non-functional Requirement` (`«subkind»` de `Requirement`); `Requirements Engineer` e `Requirements Stakeholder` (`«role»` de `Stakeholder`); `Artifact` (`«kind»`), com partições `{disjoint, complete}` entre `Simple Artifact` e `Composite Artifact`, e `{disjoint, incomplete}` entre `Information Item`, `Software Item` e `Document`.

---

## Restrições extraídas do ReqON (R1–R6, R7a–R7e, R8)

O script `scripts/extract_constraints.py` percorre `ontology.json` (pacote canônico `/ReqON`), resolve nomes/IDs e gera:
- `data/restricoes.json`: 12 regras curadas usadas nos prompts da LLM;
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
| **R3** | `:mereological structure {disjoint, complete}` — `Simple Artifact` × `Composite Artifact` | `Requirement Artifact` (herda de `Simple Artifact`) e `Requirement Document` (herda de `Composite Artifact`) são disjuntos; uma entidade não pode ser ambos. | Contradição de classificação |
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