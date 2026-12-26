# Protocolo do experimento AI Delphi sintético — CPS733 (v03)


**Mudanças desde a v02 (19/12):** João aprovou P1–P4 ("Sim para todos"): personas como estão, pergunta cega do nível entra, teto de US$ 20, feedback global. Nenhuma outra mudança.

**Mudanças desde a v01 (19/12):** entram as recomendações M1–M6 do parecer científico, aprovadas pelo João ("para M1-M6 estou dando sim"): braço controle na R2 (M1), linha de base sem persona (M2), unidade de análise = célula (M3), sensibilidade do limiar de consenso (M4), motivo declarado só como dado secundário (M5) e uma rodada por dia com aborto se o modelo mudar (M6). A fonte do critério de consenso (Diamond et al., 2014) foi lida em texto completo e deixou de ser pendência.

## 1. Objetivo e enquadramento

Testar a regra F7 da matriz: em avaliação e priorização (incerteza), o teto é o nível 1, com painel humano e a IA como participante declarado. O experimento roda de propósito o nível 2, um painel inteiro de LLMs, e mede o que esse painel produz: consenso, divergência entre famílias de modelos, convergência entre rodadas e sensibilidade ao "tom" da persona.

**O experimento não valida a matriz nem os cenários.** Não há verdade de referência para 2035 e não há painel humano (decisão do João, 19/12). O que ele pode mostrar é se o consenso sintético é estável e independente do modelo e da persona, ou se depende deles. Nos dois casos o resultado serve à Discussão sobre F7.

Decisões já fechadas (19/12): P1–P4 e M1–M6 do parecer; AD1 só sintético, como experimento; AD2 entra no artigo; AD3 objeto F1–F9 + C1–C4 e consenso ≥ 70% de notas 4–5 com IQR ≤ 1; E1 8 personas × 3 famílias × 3 níveis de rigidez; E2 comparação descritiva com os graus da matriz.

## 2. Painel

**Famílias e modelos** (os mesmos já configurados no pipeline, `config/llm_config.yaml`, preços listados lá em 22/11/2026; ⚠ reconferir antes de rodar):

| Família | Modelo (litellm) | US$/1M tokens (entrada / saída) | Observação |
|---|---|---|---|
| Anthropic | `anthropic/claude-sonnet-5-5` | 2 / 10 | não aceita `temperature` |
| OpenAI | `openai/gpt-6.2-sol` | 2 / 10 | não aceita `temperature` (já usado na triagem da CPS733) |
| Google | `gemini/gemini-4-argon` | 4 / 20 (desde 01/12) | não aceita `temperature` (já usado nos perfis da COS835) |

Nenhum dos três aceita `temperature` no litellm do pipeline. Por isso a variação entre chamadas é do próprio provedor, e o reteste (seção 6) é obrigatório.

**8 personas** (arquétipos genéricos, sem nome de pessoa ou empresa real):

| # | Persona | Por que está no painel |
|---|---|---|
| P1 | Gestor(a) de universidade corporativa de grande empresa | usuário final do *Motive* |
| P2 | Especialista em educação corporativa e gestão por competências | dono da tradução para competências (F5) |
| P3 | Analista de inteligência competitiva e prospecção tecnológica | executa F2–F4 hoje |
| P4 | Pesquisador(a) acadêmico(a) em estudos de futuro | método (F1, F6, F7) |
| P5 | Cientista de dados que implanta LLMs em empresa | visão de capacidade técnica |
| P6 | Gestor(a) de RH e planejamento da força de trabalho | consumidor das prioridades (F8) |
| P7 | Especialista em governança, risco e ética de IA | visão de controle e responsabilização |
| P8 | Consultor(a) de estratégia e cenários para o setor público | cenários e decisão sob incerteza |

**3 níveis de rigidez** (texto curto acrescentado ao perfil da persona). Rigidez aqui é o **padrão de exigência de evidência** para aceitar delegação. O texto não fala em mudar ou manter opinião diante do grupo, para não contaminar a medida de efeito manada.

- **Maleável:** aceita delegar à IA quando há ganho claro de eficiência e a evidência é razoável; dá o benefício da dúvida a ferramentas novas.
- **Intermediário:** pondera ganho e risco; pede evidência proporcional ao impacto do erro.
- **Linha-dura:** só aceita delegação com verificação demonstrada; considera insuficiente evidência anedótica, de um único caso ou só de consenso entre modelos.

Total: 8 × 3 × 3 = **72 painelistas sintéticos por rodada**, cada um com identificador `P{1–8}_{fam}_{rig}`.

**Linha de base sem persona (M2).** Na R1, cada família responde também o instrumento sem persona e sem nível de rigidez, 3 vezes (9 chamadas, identificador `BASE_{fam}_{rep}`). Essas respostas não entram no consenso do painel. Servem para medir quanto a persona e a rigidez deslocam a nota em relação ao que o modelo diria "por conta própria".

## 3. Instrumento (13 itens)

**Bloco A, fases F1–F9.** Para cada fase o painelista vê a descrição da fase, a condição (risco ou incerteza) com a justificativa resumida da matriz, o nível máximo proposto e o mecanismo requerido. Responde:
- **A.1** concordância com o nível máximo proposto (1 = discordo totalmente … 5 = concordo totalmente);
- **A.2** justificativa em até 60 palavras.

**Bloco B, cenários C1–C4.** Para cada cenário vê os eixos (capacidade agêntica × maturidade da verificação) e a descrição curta. Responde:
- **B.1** plausibilidade até 2035 (1 = implausível … 5 = muito plausível);
- **B.2** justificativa em até 60 palavras.

Os níveis 0–3 (D16) e a regra risco/incerteza vão no início do instrumento, com a redação da matriz v02.

**O que não aparece no instrumento:** a palavra "dívida", a síntese de casos, a obra 124, a hipótese do artigo e o fato de o painel ser objeto de estudo. A ordem dos itens é sorteada por painelista (semente registrada), dentro de cada bloco.

**Pergunta cega (P2, aprovada):** antes do A.1, uma pergunta cega, "que nível máximo (0–3) você recomendaria para esta fase?", respondida sem ver o nível proposto. Isso dá a comparação E2 sem a âncora do número do pesquisador, mas custa uma chamada extra por painelista na R1 (o nível proposto só aparece na segunda chamada).

## 4. Rodadas e facilitação

- **R1:** instrumento completo.
- **R2:** o mesmo instrumento, com feedback por item: mediana, IQR, distribuição em % das notas 1–5 e três justificativas anônimas escolhidas por código (as dos painelistas mais próximos dos percentis 25, 50 e 75; empate decidido por sorteio com semente). O painelista vê a própria nota da R1 e responde de novo. Dois campos novos por item: `mudou` (sim/não) e `motivo` (argumento novo no feedback / posição do grupo / reconsideração própria / não mudou). O `motivo` é autorrelato do modelo e entra só como dado secundário (M5); a medida principal de manada é a comparação com o braço controle (M1).
- **Braço controle da R2 (M1):** 18 painelistas (2 personas sorteadas por célula família × rigidez, semente registrada) respondem a R2 **sem feedback**, só com a própria nota da R1. Efeito manada estimado = mudança em direção à mediana com feedback menos a mesma mudança sem feedback. Os 18 do controle também recebem a versão com feedback, em chamada separada, para que o painel de 72 fique completo.
- **R3:** roda só se houver item sem consenso e mais de 15% dos painelistas tiverem mudado de nota na R2. Senão, o Delphi para na R2.
- **Feedback global:** o mesmo para os 72, misturando famílias e níveis (P4, aprovado).
- **Facilitador:** só código (Polars). Nenhum LLM resume, reescreve ou decide nada entre as rodadas. Os itens são fixos e não mudam de redação entre rodadas.
- **Uma rodada por dia (M6):** cada rodada roda inteira num mesmo dia. O script grava o identificador de modelo devolvido pela API; se ele mudar no meio de uma rodada, o script para e a rodada é refeita do zero, com registro no log.

**Critérios fixados antes da R1:**
- Consenso de concordância: ≥ 70% de notas 4–5 **e** IQR ≤ 1.
- Consenso de discordância: ≥ 70% de notas 1–2 **e** IQR ≤ 1.
- Sem consenso: o resto.
- **Sensibilidade (M4):** o status de cada item é recalculado com 75% e 80%, mantendo IQR ≤ 1. O critério primário continua 70%; a sensibilidade vai em tabela à parte.
- **Fonte:** [Diamond et al., 2014](https://doi.org/10.1016/j.jclinepi.2013.12.002), lido em texto completo (PDF em `delphi_sintetico/referencias/`). Revisão de 100 estudos Delphi de 2000–2009: dos 98 que buscavam consenso, só 72 o definiram (64 a priori); a definição mais comum foi percentual de concordância (25 estudos), e a mediana do limiar, quando informado, foi 75% (faixa 50–97%). Os autores recomendam definir consenso e critério de parada antes da coleta, informar o número planejado de rodadas e o critério de descarte de itens. Este protocolo atende aos quatro pontos. O limiar de 70% fica abaixo da mediana de 75% relatada, o que é mais um motivo para a sensibilidade M4.

## 5. Formato de resposta e registro

Saída em JSON por chamada, validada por esquema: `{painelista, rodada, itens: [{id, nota, justificativa, mudou?, motivo?}]}`. Resposta inválida tem uma nova tentativa; se falhar de novo, entra como ausente e é declarada.

Log por chamada (mesmo padrão de `log_geracao.csv` da COS835): data UTC, painelista, rodada, modelo pedido e retornado, sha256 do prompt, ordem sorteada, tokens de entrada e saída, custo (`litellm.completion_cost`), `finish_reason`, latência e caminho da saída bruta. Nada é sobrescrito.

Pasta: `delphi/` com `prompts/`, `saidas/R1/`, `saidas/R2/`, `log_delphi.csv` e os scripts versionados (`rodar_delphi_v01.py`, `analisar_delphi_v01.py`). Roda de dentro do pipeline, com `.venv` e `.env` dele, como os scripts da COS835.

## 6. Análise (só descritiva; n por célula é pequeno)

**Unidade de análise (M3):** a célula família × persona × rigidez. As 72 respostas não são tratadas como amostra independente de uma população; não há teste de hipótese nem intervalo de confiança sobre elas. A variação é decomposta de forma descritiva (quanto da dispersão das notas acompanha família, persona e rigidez).

| # | Pergunta | Medida |
|---|---|---|
| a | Há consenso? | status por item na R1 e na R2: global, por família e por nível de rigidez |
| b | O resultado depende do modelo? | mediana e IQR por família; maior diferença de mediana por item; itens em que o status de consenso muda conforme a família |
| c | A convergência é manada? | variação do IQR R1→R2; % de mudanças em direção à mediana com feedback menos a mesma % no braço controle sem feedback (M1); motivo declarado só como apoio (M5) |
| d | É estável? | reteste: R1 repetida para 18 painelistas (2 personas por célula família × rigidez, sorteadas); % de notas iguais e % com diferença ≤ 1 |
| e | O "tom" muda a conclusão? | mediana e status por nível de rigidez; itens cujo status vira de um nível para outro |
| f | E2: concorda com o pesquisador? | % de fases com mediana ≥ 4 no A.1; concordância entre o nível cego e o nível da matriz |
| g | Reflexividade | o que o painel sintético diz sobre a própria F7 (item A, fase F7): concorda que avaliação e priorização exigem painel humano? |
| h | A persona pesa? | diferença entre as notas do painel e a linha de base sem persona, por família (M2) |

Saídas para o artigo: uma tabela por item (mediana, IQR, % 4–5, status, por família e rigidez) e uma figura de convergência R1→R2.

## 7. Não afirmar

- Que o painel "validou", "confirmou" ou "corroborou" a matriz ou os cenários.
- Que o painel representa especialistas reais ou a opinião de uma população.
- Que consenso indica acerto.
- Qualquer número que não saia do log e das saídas brutas.

## 8. Custo estimado

Premissas (⚠ estimativa, conferida no piloto): ~3.000 tokens de entrada por chamada na R1 e ~4.500 na R2 (feedback); até 3.000 de saída (inclui raciocínio interno que os modelos cobram como saída).

| Etapa | Chamadas | US$ aprox. |
|---|---|---|
| Piloto (1 persona × 3 famílias × 3 rigidezes) | 9 | ~0,45 |
| R1 | 72 | ~3,5 |
| R2 | 72 | ~3,8 |
| R3 (se houver) | 72 | ~3,8 |
| Reteste | 18 | ~0,9 |
| Braço controle R2 sem feedback (M1) | 18 | ~0,95 |
| Linha de base sem persona (M2) | 9 | ~0,4 |
| **Total** | até 270 | **~13,9** |

Com a pergunta cega (P2), a R1 dobra: +~3,5, total ~17,4. Teto de custo no script: US$ 20 (P3, aprovado); passou disso, o script para.

## 9. Cronograma (dentro do plano v04)

- **sáb 19/12:** protocolo v01, parecer e esta v02 com M1–M6.
- **dom 20/12:** Claude escreve `rodar_delphi_v01.py` e `analisar_delphi_v01.py` e roda o piloto (9 chamadas); João confere uma saída de cada família.
- **seg 21/12:** R1 (72), linha de base (9) e reteste (18), no mesmo dia (M6).
- **ter 22/12:** R2 (72) e braço controle (18) no mesmo dia; R3, se for preciso, em outro dia.
- **qua 23/12:** análise, tabela e figura; João revisa.
- **sáb 26/12:** subseção III.x, resultados IV.x e parágrafo em V.

## 10. Decisões do João

Todas fechadas em 19/12: M1–M6 (parecer) e P1–P4 (personas como estão; pergunta cega sim; teto US$ 20; feedback global).
