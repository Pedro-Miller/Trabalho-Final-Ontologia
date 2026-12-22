# Revisão do experimento de auditoria com ReqON

## O que mudou entre as versões

| Versão | Evidência | Como interpretar |
|---|---|---|
| main, f699ba4 | 15 histórias sintéticas, 30 respostas, catálogo de 33 relações | Base do artigo inicial em PDF. A execução usou os prompts e o bloco de regras dessa versão. |
| dev/giulia, 0a95d4b | 23 arquivos alterados ou adicionados. Catálogo de 41 relações, 19 histórias no conjunto estendido, scripts de avaliação, chat, gráficos e relatório Word | O Gemini ampliou a implementação. Os arquivos user_stories.json e results_raw.json continuaram idênticos aos da main. |
| Continuação em dev/giulia | 24 histórias, 48 prompts, testes locais e avaliação por rodada | Etapa de preparação para a segunda e a terceira rodadas. Os resultados finais estão em runs/v2 e runs/v3. |

O ganho do primeiro commit de desenvolvimento foi incluir GORO, preservar metadados de derivação e agregação, explicitar as duas direções de R5 e permitir recalcular métricas. A seleção das relações ainda é específica do ReqON. O arquivo de estereótipos é uma entrada manual. Verificar identidade e nome de classe não comprova seu estereótipo.

## Correções e testes

- **Extração.** Os verbos continuam curados. Cada quantificador usa a multiplicidade da extremidade de destino. No teste de R1, alterar 1..* para 0..* e inverter a ordem das pontas deixa o engenheiro opcional no texto. O extrator recusa mudanças incompatíveis nas partições e heranças de R3/R8.
- **Papéis.** Especializar Stakeholder classifica o mesmo indivíduo. A existência de outro Stakeholder ligado ao engenheiro não decorre da especialização. A multiplicidade de documentos por engenheiro admite zero. A resposta interativa sobre o engenheiro fictício requer revisão crítica no artigo. A pergunta já solicitava outro problema ontológico. O chat novo não envia o gabarito ao modelo.
- **Experimento.** Os exemplos em R7a e R7c antecipavam US-13 e US-14. Os prompts agora compartilham a política de omissão e não incluem exemplos resolvidos. A condição com regras ainda exige um ID, portanto o custo mede também essa diferença de saída. Para avaliar o efeito isolado do contexto, uma ablação futura pode suprimir os IDs em ambas as condições.
- **Gabaritos.** US-08 omite o conteúdo. US-14 evita uma hierarquia cíclica. US-15 isola a negação de toda dependência relacional. US-18 explicita o interesse de Rafael. US-19 esclarece o papel do cliente. US-20 e US-23 negam obrigações de R4 e R5. US-21, US-22 e US-24 controlam falsos positivos de R6, R8 e R7d. US-10 e US-17 aceitam IDs alternativos.
- **Retomada.** A chave antiga usava apenas história e condição. Agora uma pasta guarda a configuração e os prompts exatos. Respostas inválidas podem ser substituídas na retomada. Os totais medem as respostas retidas, sem contabilizar o custo de tentativas descartadas. A avaliação exige pares completos e consistentes.

## Evidência para o artigo

A reavaliação local da main encontrou 7/15 contra 15/15 em status e 0/4 contra 4/4 na identificação da classe esperada em omissões. A acurácia balanceada foi 63,6% contra 100%. A identificação de regra foi 11/11 com contexto. A condição sem contexto era obrigada a devolver ID nulo, portanto essa métrica e o acerto estrito por ID são inaplicáveis a ela. O consumo total passou de 7.755 para 25.418 tokens.

O resultado mede conformidade textual com o recorte fornecido. A omissão documental depende da política de completude adotada. Não há prova de inconsistência lógica do ReqON completo, avaliação independente de alucinações ou implementação do caminho TONTO–OWL/gUFO previsto originalmente. As novas histórias são testes de desenvolvimento, não uma amostra independente.

## Fontes da disciplina

- UFO e UFO A20262, slides 14–17. Rigidez, identidade e dependência de papel.
- revisaoGenEsp20262, slides 9–10. Independência entre cobertura e disjunção.
- Part-of 1 2026, slides 3–4. Agregação e composição. Em R6 a exclusividade vem do limite 0..1. A regra de dois componentes de Composite Artifact está fora das doze regras selecionadas.

Para reprodução, consulte o README. O relatório final consolidado está em `report/Relatorio_Final_Ontologias_LLMs.docx` (os scripts geradores de relatório e os rascunhos intermediários foram removidos da branch para manter apenas o pipeline, os testes, os dados das execuções e o artigo final).
