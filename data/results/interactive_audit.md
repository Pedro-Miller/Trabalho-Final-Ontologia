# Síntese da Auditoria Interativa (ReqON / UFO)

> **Nota metodológica e de rastreabilidade:** os logs JSON brutos das três sessões originais realizadas com `gemini-3.5-flash-lite` não estavam versionados no repositório inicial. As transcrições integrais foram preservadas no **Apêndice C** do relatório (`report/Relatorio_Auditoria_User_Stories_UFO.docx`). O script `scripts/chat_audit.py` foi adicionado ao repositório para que todas as sessões futuras sejam persistidas automaticamente em `data/results/chat_logs/`.

## Sessões realizadas

### Sessão A — `US-05` (`R1`, omissão)
- O modelo identificou a ausência de `Requirements Engineer` responsável pelo `Requirement Document DR-05` e propôs reparo concreto (`"O Requirements Engineer João é responsável pelo Requirement Document DR-05..."`).
- A versão corrigida foi re-auditada via `/test` (JSON estrito, `temperature=0.0`) e retornou `status=valido`.
- No cenário contrafactual (relaxar `R1` de `1..*` para `0..*`), o modelo julgou a mudança injustificável à luz da UFO.
- Ao ser questionado sobre um `Requirements Engineer` fictício sem vínculo com `Stakeholder`, apontou espontaneamente violação colateral de `R7d`. *(Nota pós-revisão: a menção a "vínculo com Stakeholder" reflete a formulação original imprecisa de `R7d`; na versão revisada de `extract_constraints.py`, esclarece-se que `Requirements Engineer` especializa `Stakeholder` e depende da relação `responsible for` com `Requirement Document`.)*

### Sessão B — `US-12` (`R8`, contradição)
- O modelo defendeu a disjunção entre `Information Item` e `Document` sob `:nature {disjoint, incomplete}` como escolha ontológica para evitar ambiguidade de individuação.
- Manteve postura normativa de auditor (corrigir a história contra o modelo normativo, em vez de contestá-lo) e identificou que alterar `R8` não afeta diretamente `R3` por se tratarem de partições independentes.

### Sessão C — `US-15` (`R7d`, anti-rigidez relacional)
- Explicou anti-rigidez relacional em termos de UFO (*"órfãos ontológicos"*).
- Apontou ambiguidade na formulação textual de `R7d` ao avaliar o reparo mínimo (relação fundante conjuntiva vs. disjuntiva).
- Contrastou `R7c` (contradição estática entre categorias) com `R7d` (dependência existencial relacional no nível de instâncias).

## Cinco padrões emergentes

1. **Encadeamento de restrições** (`R1` → `R7d`) não induzido explicitamente pela pergunta.
2. **Análise de justificabilidade** de alterações no modelo à luz da UFO.
3. **Detecção de ambiguidade** no bloco de restrições extraído em linguagem natural.
4. **Postura normativa explícita** (auditar contra o modelo normativo, não contestá-lo).
5. **Consciência de fronteira** (declarar quando a pergunta sai do escopo das restrições fornecidas).
