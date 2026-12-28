# Dicionário de dados

Todos os CSVs usam UTF-8 e vírgula. Listas dentro de uma célula são separadas por ponto e vírgula.

## Identificadores

`O` + número: obra vinda da busca nas bases. `E` + número: obra vinda do *snowballing*. `AUD` + número: registro da auditoria dos excluídos; a AUD045 entrou no corpus como O266. `S1`, `S2`, `M20` e `M23`: obras usadas como semente e fora do corpus.

## Códigos

- **Fases:** F1 enquadramento; F2 varredura e triagem; F3 detecção de sinais fracos; F4 análise e estruturação; F5 interpretação; F6 geração de cenários; F7 avaliação e priorização; F8 decisão e tradução em ação; F9 comunicação e registro.
- **Níveis de delegação:** 0, a pessoa executa; 1, a IA sugere e a pessoa decide cada item; 2, a IA executa e a pessoa verifica por amostragem ou exceção; 3, a IA executa sem verificação humana. `nd`: não descrito.
- **Verificação:** `risco`, conferência contra uma referência; `contestação`, juízo humano que questiona a saída; `ambos`; `ausente`; `não descrito`.
- **Classificação:** `conforme`; `dívida de coordenação`, quando (i) a delegação passa do teto da fase ou (ii) uma fase de incerteza só tem verificação de risco e a fonte declara dispensar o juízo humano; `indeterminado`; `não aplicável`.
- **Grupos temáticos:** G1 *skills foresight*; G2 *horizon scanning*, *weak signals* e tendências; G3 cenários, modelagem participativa e Delphi; G4 *workflows* de ciclo completo; G5 revisões, *benchmarks*, *forecasting* computacional e estudos transversais; G6 *technology opportunity discovery*, convergência e previsão com patentes e artigos.
- **Cenários 2035:** C1 a C4, pela combinação de capacidade agêntica e maturidade da verificação.

## `dados/corpus`

- `corpus.csv`: uma linha por obra. `base_da_classificacao` diz se a leitura foi do texto completo ou só do resumo. `nivel_observado` segue a ordem das fases; um valor único vale para todas. `condicao_divida` diz qual das duas condições a obra com dívida atende (todas atendem à `i`). `desempate` é `sim` nas obras indeterminadas pelo critério de desempate: fase de incerteza só com verificação de risco, sem dispensa declarada do juízo humano. `leitura_integral` marca as obras lidas por inteiro, antes ou depois da classificação, e `ressalva_da_leitura` registra o que essa leitura acrescenta ou questiona sem mudar a classificação. `analise` é a frase que justifica a classificação; `FT` ou "texto completo" indica que ela se apoia no texto completo. `chave_bib` liga a obra a `corpus.bib`.
- `bibliometria.csv`: ano, veículo, tipo, idioma e citações no OpenAlex (vazio quando não há dado).

## `dados/matriz`, `cenarios`, `futures_wheel` e `mapa_2x2`

- `matriz_delegacao.csv`: por fase, condição (risco ou incerteza), teto (`nivel_admissivel`), mecanismo e obras de apoio. A versão `v02` é a que os painelistas do Delphi viram.
- `cenarios_2035.csv`: por cenário e fase. `nivel_provavel` (premissa do estudo) e `teto` se referem ao juízo principal da fase, e `divida` é `true` quando o primeiro passa do segundo. Em C1 e C3, o teto é o da matriz; em C2 e C4, com verificação madura, só o de F3 muda, de 1 para 2. `nivel_3_em_subtarefa_mecanica` diz se o nível 3 é admitido em subtarefas mecânicas e reversíveis da fase, sem mudar o teto dela. `divida_se_nivel_3_so_em_subtarefa` refaz a conta na hipótese de o nível 3 ficar restrito a essas subtarefas: C4 passa de 8 para 5 fases com dívida.
- `futures_wheel.csv`: um registro por par nó e obra. `ordem_anel` é a ordem da consequência; `pai` é o nó de origem.
- `mapa_2x2.csv`: `delegacao` é `comp` (a pessoa decide ou valida) ou `alta`; `verificacao` é `rob` (com procedimento) ou `fra` (frágil).

## `dados/selecao`

- `log_buscas.csv`: uma linha por execução de busca, com a sintaxe usada e as contagens.
- `triagem_*.csv`: decisão do classificador por registro com resumo: `include`, `exclude` ou `manual_review`. `perfil` é a versão das regras em `protocolo/perfil_de_triagem_v3.yaml`. A rodada anterior de *snowballing* (71 registros) fica à parte e não compõe as contagens do corpus.
- `validacao_cega_60.csv`: julgamento do autor e do classificador nos mesmos 60 registros.
- `auditoria_excluidos_60.csv`: revisão de 60 registros que o classificador excluiu.
- `revisao_encaminhados_*.csv`: decisão do autor sobre os registros encaminhados, pareceres de apoio dos modelos e situação final. `adjacente` fica só no referencial; `familia_obra_5` conta junto com a obra O5.
- `snowballing_sementes.csv` e `snowballing_funil_coleta.json`: sementes e contagens da coleta.

## `delphi`

- `saidas/<etapa>/<painelista>.json`: *prompt* e resposta bruta. Etapas: `piloto`, `R1`, `base` (sem persona), `reteste`, `R2`, `R2_controle` (sem *feedback*) e `R3`.
- Painelista: `P1` a `P8` (persona), `cla`, `gpt` ou `gem` (família do modelo) e `mal`, `int` ou `dur` (exigência de evidência: maleável, intermediária ou linha-dura).
- `log_delphi.csv` e `log_delphi_v02.csv`: uma linha por chamada, com modelo, *tokens*, custo e latência. O primeiro cobre o piloto; o segundo, as demais etapas.
- `analise/`: tabelas geradas pelos `analisar_delphi_*.py`.
