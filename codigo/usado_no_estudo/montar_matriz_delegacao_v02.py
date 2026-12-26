"""Insumo 3, v02 (09/12/2026): mesma matriz aprovada (M1–M5; M2 opção A), com a redação revisada
(skills humanizer e no-ai-slop). Níveis, condições e evidências idênticos à v01; o script confere isso."""
import polars as pl
E=pl.read_csv("outputs/insumos_artigo_v01/extracao_41_v01.csv",infer_schema_length=0)
V1=pl.read_csv("outputs/insumos_artigo_v01/matriz_delegacao_v01.csv",infer_schema_length=0)
M=[
("F1","Enquadramento","definição do escopo, das perguntas, do horizonte, das fontes e dos critérios de relevância","incerteza",
 "o erro típico é a omissão: o que ninguém perguntou não aparece em amostra alguma",1,
 "enquadramento feito e registrado por humanos; a IA pode sugerir alternativas; revisão por pessoas de perspectivas diferentes",
 "168;177;217;251","humanos definem perguntas, filtros, protocolo e critérios (texto completo)"),
("F2","Varredura e triagem","recuperação, coleta, deduplicação e triagem de documentos por um critério declarado","risco",
 "o erro (falso negativo ou falso positivo frente ao critério) é definível antes, e sua taxa pode ser estimada numa amostra rotulada",2,
 "amostra rotulada por humanos, recall e precisão contra uma referência, auditoria dos excluídos; nível 3 apenas em subtarefa mecânica e reversível, como a deduplicação por DOI",
 "23;53;230;217","recall medido (23); coleta quase toda delegada (230); agentes autônomos testados apenas no scanning (217)"),
("F3","Detecção de sinais fracos","identificação do que é novo ou emergente antes de existir referência","incerteza",
 "o sinal fraco não tem referência rotulada quando aparece; só se valida depois",1,
 "validação por especialistas, em entrevista ou workshop, e triangulação de métodos; o backtesting retrospectivo conta como indício",
 "53;251;43;146","F1 baixo contra sinais validados por humanos (53); consenso apenas entre LLMs, sem humanos (146)"),
("F4","Análise e estruturação","agrupamento, extração de relações, ontologias e ligação entre tecnologias e competências","risco",
 "com rastreabilidade, a saída pode ser conferida contra a fonte",2,
 "rastreabilidade até a fonte e comparação com estrutura feita por humanos; o consenso entre modelos pode reforçar essas conferências, mas não as substitui",
 "168;146;11;7","rastreabilidade e comparação com FCM feito por humanos (168); triangulação de três métodos (11)"),
("F5","Interpretação","significado dos sinais e tendências para as competências da organização; separação entre tendência e ruído","incerteza",
 "depende de contexto organizacional que os dados não contêm",1,
 "interpretação contextual feita por humanos, que contestam a leitura proposta pela IA",
 "1;251;29","agentes ampliam a cobertura e humanos fundamentam no contexto (1); escores de vulnerabilidade atribuídos só por modelos (29)"),
("F6","Geração de cenários","produção de futuros alternativos e narrativas","incerteza",
 "não existe futuro de referência para conferir a saída, e o texto fluente induz confiança excessiva",1,
 "a saída vale como rascunho até passar por contestação e síntese humanas; a checagem de consistência pode ser automatizada (subtarefa de risco, nível 2)",
 "18;230;6;44","contestação participativa e risco de confiança excessiva (18); correção por especialistas (230); consistência automatizada (44)"),
("F7","Avaliação e priorização","pontuação, Delphi e ranking de tecnologias e competências","incerteza",
 "mistura previsão, que só se confere depois, com juízo de importância",1,
 "painel humano em que a IA entra como participante declarado; validação retrospectiva apenas da parte preditiva; a convergência do painel, sozinha, não prova validade",
 "177;124;12;8","convergência insuficiente como critério (177); 85% de concordância com um especialista, sem generalização (124); IA ao lado de sete especialistas (12)"),
("F8","Decisão e tradução em ação","escolha do futuro preferível e das competências a desenvolver (Model e Moment da UC)","incerteza + juízo normativo",
 "envolve valores e responsabilização, além de conhecimento",0,
 "decisão tomada e assumida por humanos; a IA entra apenas como insumo redigido",
 "217;54;3","julgamento e responsabilização humanos (217); agente que altera a lógica de decisão sem critério de verificação (54)"),
("F9","Comunicação e registro","relatórios, painéis e explicação de agrupamentos","risco",
 "a fidelidade ao que foi decidido pode ser conferida contra as fontes",2,
 "conferência de fidelidade contra as decisões e as fontes, com rastreabilidade",
 "230;6;20","relatório produzido por IA (230); painéis e radar para transparência (6); LLM explica agrupamentos (20)"),
]
cols=["fase_id","fase","descricao","condicao","justificativa_condicao","nivel_admissivel","mecanismo_requerido","evidencia_ordens","evidencia_resumo"]
df=pl.DataFrame(M,schema=cols,orient="row").with_columns(pl.lit("APROVADA pelo João em 08/12/2026 (M1–M5; M2 opção A); redação v02 revisada em 09/12/2026").alias("situacao"))
falt=[o for s in df["evidencia_ordens"] for o in s.split(";") if o not in set(E["ordem"])]
assert not falt, falt
for c in ["fase_id","condicao","evidencia_ordens"]: assert df[c].to_list()==V1[c].to_list(), c
assert df["nivel_admissivel"].cast(str).to_list()==V1["nivel_admissivel"].to_list(), "níveis"
txt=" ".join(" ".join(r) for r in df.select(["descricao","justificativa_condicao","mecanismo_requerido","evidencia_resumo"]).rows())
assert "—" not in txt and "–" not in txt, "travessão na redação"
df.write_csv("outputs/insumos_artigo_v01/matriz_delegacao_v02.csv")
print("v02 ok: níveis, condições e evidências iguais à v01; sem travessões")
