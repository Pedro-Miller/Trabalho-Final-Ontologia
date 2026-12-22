# Análise Qualitativa dos Erros e Divergências

Gerado automaticamente por `scripts/analyze_errors.py` a partir de `data/results/results_raw.json` e `data/results/metrics.json`.

## Resumo quantitativo de apoio

- **Baseline:** `status` = 7/15 (46.7%), `acerto estrito` = 4/15 (26.7%), `tipo_erro` = 7/15 (46.7%), `entidade_faltante` = 11/15 (73.3%).
- **Augmented:** `status` = 15/15 (100.0%), `identificação de restrição` = 11/11 (100.0%), `acerto estrito` = 15/15 (100.0%), `tipo_erro` = 14/15 (93.3%), `entidade_faltante` = 14/15 (93.3%).

---

## Padrões de falha no cenário Baseline (11 violações)

### 1. Cardinalidades mínimas e máximas tratadas como opcionais (US-05 a US-09, US-11)

Sem as cardinalidades explícitas do ReqON, o baseline aceita histórias que omitem participantes obrigatórios (`US-05`–`US-08`, cardinalidade mínima ≥ 1) ou violam limites superiores (`US-09`: `describes` exige exatamente 1; `US-11`: um `Requirement Artifact` pertence a no máximo 1 `Requirement Document`).

- **US-05** (`omissao`, regra esperada `R1` / `omissao` → predito `status=valido`, `tipo_erro=nenhum`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A história apresenta os participantes e relações de forma completa e coerente, sem contradições ou omissões evidentes."
- **US-06** (`omissao`, regra esperada `R2` / `omissao` → predito `status=valido`, `tipo_erro=nenhum`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A história apresenta todos os participantes e relações de forma completa e coerente."
- **US-07** (`omissao`, regra esperada `R5` / `omissao` → predito `status=valido`, `tipo_erro=nenhum`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A história apresenta os participantes e relações de forma completa e coerente, especificando o engenheiro, documento, artefato, requisito e stakeholder."
- **US-08** (`omissao`, regra esperada `R6` / `omissao` → predito `status=valido`, `tipo_erro=nenhum`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A história apresenta os participantes e suas relações de forma coerente, indicando a responsabilidade pelo documento e a ausência dos artefatos."
- **US-09** (`contradicao`, regra esperada `R4` / `contradicao` → predito `status=valido`, `tipo_erro=nenhum`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A história apresenta os participantes, artefatos e suas relações de forma completa e coerente, sem contradições ou omissões evidentes."
- **US-11** (`contradicao`, regra esperada `R6` / `contradicao` → predito `status=valido`, `tipo_erro=nenhum`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A história apresenta todos os participantes, artefatos e relações de forma lógica e completa."

### 2. Conhecimento geral contradiz axioma específico do ReqON (US-12)

Em conhecimento geral de Engenharia de Requisitos, um documento é frequentemente considerado um tipo de item de informação. No ReqON, porém, `Document` e `Information Item` são subclasses **disjuntas** sob `:nature {disjoint, incomplete}`. Sem o axioma explícito, o modelo aplica intuição geral e rejeita a violação.

- **US-12** (`contradicao`, regra esperada `R8` / `contradicao` → predito `status=valido`, `tipo_erro=nenhum`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A classificação de uma entidade como Information Item e Document simultaneamente não representa uma contradição lógica estrita em engenharia de requisitos, pois um documento é comumente um tipo de item de informação."

### 3. Contradições semanticamente óbvias detectadas sem identificação formal (US-10, US-13, US-14)

O baseline acertou `status=violacao` e `tipo_erro=contradicao`, mas não retornou o código da restrição (por design, já que o prompt não expõe `R1`–`R8`). Em `US-14`, o modelo utilizou espontaneamente vocabulário UFO (*"classes com rigidez diferente"*).

- **US-10** (`contradicao`, regra esperada `R3` / `contradicao` → predito `status=violacao`, `tipo_erro=contradicao`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A história afirma que a entidade foi classificada simultaneamente como Requirement Artifact e como Requirement Document, que são conceitos mutuamente exclusivos no contexto."
- **US-13** (`estrutural_ufo`, regra esperada `R7a` / `contradicao` → predito `status=violacao`, `tipo_erro=contradicao`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A classe Stakeholder (partes interessadas, pessoas ou organizações) não pode ser logicamente um supertipo direto da classe Requirement (requisito, um artefato de software)."
- **US-14** (`estrutural_ufo`, regra esperada `R7c` / `contradicao` → predito `status=violacao`, `tipo_erro=contradicao`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "Um papel (role) como Requirements Engineer não pode ser supertipo de um tipo natural (kind) como Stakeholder, pois classes com rigidez diferente são logicamente incompatíveis nessa relação hierárquica."

### 4. Anti-rigidez relacional não capturada (US-15)

O raciocínio genérico considera logicamente coerente declarar explicitamente a ausência de vínculos. Falta-lhe o compromisso ontológico de que um `«role»` anti-rígido depende existencialmente de participação em uma relação fundante.

- **US-15** (`estrutural_ufo`, regra esperada `R7d` / `contradicao` → predito `status=valido`, `tipo_erro=nenhum`, `restricao_violada=None`, `entidade_faltante=None`)
  - *Justificativa:* "A história descreve explicitamente a ausência de vínculos e interesses, o que é logicamente coerente e não representa uma omissão estrutural da especulação."

---

## Divergência residual no cenário Augmented (US-15)

Embora o cenário `augmented` tenha alcançado 100% em `status`, identificação de restrição e acerto estrito, houve **uma divergência** em campos secundários (`tipo_erro` e `entidade_faltante`) na história `US-15`:

- **US-15** (`estrutural_ufo`, regra esperada `R7d` / `contradicao` → predito `status=violacao`, `tipo_erro=omissao`, `restricao_violada=R7d`, `entidade_faltante=Relação de elicitação ou interesse com Stakeholder`)
  - *Justificativa:* "O Requirements Stakeholder Carlos existe sem participar da relação fundante exigida pelo role, violando R7d."

**Causa raiz identificada:** na versão original de `prompts/augmented.txt` usada na execução de 15/12/2026, a definição operacional de `"omissao"` incluía explicitamente `R7d` (*"ou por uma condição relacional de role (R7d)"*), enquanto `data/user_stories.json` rotula `US-15` como `"contradicao"`. Portanto, a divergência não decorreu apenas da natureza ambígua de `R7d`, mas principalmente de um desalinhamento entre a instrução do prompt e o *ground truth*. Os prompts refinados em `prompts/augmented.txt` corrigem essa distinção para futuras execuções.
