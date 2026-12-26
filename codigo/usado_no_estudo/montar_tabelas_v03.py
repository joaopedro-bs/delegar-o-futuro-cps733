#!/usr/bin/env python3
"""Tabelas do artigo em LaTeX (booktabs), geradas dos CSVs vigentes. Uso (na raiz da disciplina): python3 levantamento/montar_tabelas_v03.py"""
import csv; from termos_en import enl
csv.field_size_limit(10**7)
from collections import defaultdict
from pathlib import Path
O = Path("outputs/insumos_artigo_v08"); G = O/"tabelas"; G.mkdir(exist_ok=True); [q.unlink() for q in G.glob("tab_*.tex")]; A = Path("delphi_sintetico/analise")
rd = lambda p: list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))
s = rd(O/"sintese_casos_v09.csv"); S = {r["ordem"]: r for r in s}; co = [r for r in s if r["grupo"] == "corpus"]
FT = {r["ordem"] for r in rd(O/"extracao_165_v01.csv") if r["base"] == "texto completo"}
kO = lambda o: (o[0] == "E", int(o.lstrip("E")))  # 52 primeiro, depois as do snowballing
esc = lambda t: t.replace("(F1 de 10,1%", "(medida F1 de 10,1%").replace("&", r"\&").replace("%", r"\%").replace("⚠ ", "").replace("⚠", "").replace("–", "--").replace("≈", "cerca de ")
cit = lambda os: r"\cite{" + ",".join(S[o]["chave"] for o in os) + "}"
def tab(nome, cap, cols, head, rows, larga=True, tam=r"\footnotesize", nota=""):
    e = "table*" if larga else "table"
    t = [f"\\begin{{{e}}}[t]", r"\centering", f"\\caption{{{cap}}}", f"\\label{{tab:{nome}}}", tam, r"\renewcommand{\arraystretch}{1.1}", f"\\begin{{tabular}}{{{cols}}}", r"\toprule", " & ".join(rf"\textbf{{{h}}}" for h in head) + r" \\", r"\midrule"]
    t += [r"\midrule" if r is None else " & ".join(r) + r" \\" for r in rows] + [r"\bottomrule", r"\end{tabular}"] + ([rf"\par\vspace{{2pt}}\parbox{{\linewidth}}{{\scriptsize {nota}}}"] if nota else []) + [f"\\end{{{e}}}"]
    (G/f"tab_{nome}.tex").write_text("% Gerada por levantamento/montar_tabelas_v03.py\n" + enl("\n".join(t)) + "\n", encoding="utf-8")
P = lambda w: rf">{{\raggedright\arraybackslash}}p{{{w}}}"
# 1 Matriz
tab("matriz_delegacao", "Matriz de delegação humano--IA por fase da prospecção", f"l{P('2.6cm')}{P('2.0cm')}c{P('6.6cm')}{P('3.2cm')}", ["Fase", "Nome", "Condição", "Teto", "Mecanismo de verificação requerido", "Evidência no corpus"],
    [[r["fase_id"], esc(r["fase"]), esc(r["condicao"]), r["nivel_admissivel"], esc(r["mecanismo_requerido"]), cit(r["evidencia_ordens"].split(";"))] for r in rd(O/"matriz_delegacao_v04.csv")],
    nota="Níveis: 0, humano; 1, humano no laço; 2, humano sobre o laço; 3, humano fora do laço. O nível 3 só é admitido em subtarefa mecânica e reversível de fase de risco.")
# 2 Síntese por veredito
V = [("conforme", "Conforme"), ("divida", "Dívida de coordenação"), ("indeterminado", "Indeterminado"), ("nao_aplicavel", "Não aplicável")]
g = {v: sorted((r["ordem"] for r in co if r["veredito"] == v), key=kO) for v, _ in V}
E1 = {r["ordem"] for r in co if r["origem"] != "snowballing v02"}; q_ = lambda L: [str(sum(o in E1 for o in L)), str(sum(o not in E1 for o in L)), str(len(L)), str(sum(o in FT for o in L))]
tab("sintese", "Classificação das 165 obras pela matriz", f"lcccc{P('6.7cm')}", ["Veredito", "Busca e auditoria", "\\emph{Snowballing}", "Total", "Texto completo", "Referências"], [[n, *q_(g[v]), cit(g[v]) if v in ("conforme", "divida") else "lista no material suplementar"] for v, n in V] + [None, ["Total", *q_([r["ordem"] for r in co]), ""]], nota="As 113 obras do \\emph{snowballing} foram classificadas só pelo resumo; para elas, o autor aceitou em conjunto as propostas do Claude, sem alteração.")
# 3 Dívidas
M = {"5": ("F2, F3", "2--3", "comparação retrospectiva com o \\emph{Hype Cycle}", "sinal fraco (incerteza) coberto só por mecanismo de risco"), "29": ("F5, F7", "2--3", "consenso entre três modelos", "nível acima do teto, sem revisão humana descrita"), "44": ("F6", "2", "não descrita", "nível acima do teto"), "54": ("F7, F8", "n.d.", "não descrita", "agente altera a lógica de decisão sem critério"),
     "67": ("F6, F7", "2", "não prevista", "nível acima do teto (prescrita)"), "111": ("F7", "2", "amostra reservada e revisão manual de 364 tarefas", "nível acima do teto"), "124": ("F7", "2", "concordância de 85\\% com um único especialista", "nível acima do teto, com amostra de um"), "146": ("F2--F4", "2--3", "consenso entre LLMs e métricas internas", "sinal fraco coberto só por mecanismo de risco"), "230": ("F2, F6, F9", "3 em F2", "não prevista na coleta", "nível acima do teto na coleta (prescrita)"),
     "E006": ("F3", "3", "um caso retrospectivo", "nível acima do teto; proposta para dispensar o juízo humano"), "E007": ("F1, F2", "n.d.", "não prevista", "escopo delegado à IA sem verificação (prescrita)"), "E029": ("F2, F4, F9", "3", "não prevista", "nível acima do teto (prescrita)"), "E033": ("F5", "2", "não descrita", "nível acima do teto"),
     "E056": ("F7", "2", "semelhança com um painel humano de 2014", "nível acima do teto"), "E062": ("F7", "2", "comparação com um painel humano anterior", "nível acima do teto"), "E118": ("F3", "3", "acurácia em seis tecnologias de teste", "nível acima do teto; dispensa especialistas nos rótulos"), "E129": ("F7", "2--3", "critérios de qualidade da OCDE", "nível acima do teto: painel simulado"),
     "E133": ("F7", "2", "semelhança de texto com opiniões de especialistas", "nível acima do teto")}
assert sorted(M, key=kO) == g["divida"]
import re
def fs(x):  # expande "F2--F4"
    q = [int(v) for v in re.findall(r"F(\d)", x)]; return set(range(q[0], q[1]+1)) if "--" in x else set(q)
for o, m in M.items():
    cs = dict(zip([int(v) for v in re.findall(r"F(\d)", S[o]["fases"])], S[o]["nivel_obs"].split(";"))); assert fs(m[0]) <= {int(v) for v in re.findall(r"F(\d)", S[o]["fases"])}, o
    nv = {cs[f] for f in fs(m[0]) if f in cs}; assert m[1].replace("--", "-").replace("n.d.", "nd").split(" ")[0] in nv, (o, m[1], nv)
sem = [r for r in s if r["grupo"] == "semente"]; assert len(sem) == 2 and all(r["veredito"] == "conforme" for r in sem)
tab("divida_sintese", "Obras com dívida de coordenação", f"{P('1.6cm')}{P('3.2cm')}c{P('4.8cm')}{P('5.0cm')}", ["Obra", "Fases em questão", "Nível", "Verificação relatada", "Motivo"], [[cit([o]) + ("" if o in FT else r"$^\dagger$"), *M[o]] for o in g["divida"]] + [None] + [[r"\cite{"+r["chave"]+"}", r["fases"].replace(";", ", "), "n.d." if r["nivel_obs"] == "nd" else "0--2", "contestação e mecanismo de risco" if r["mecanismo"] == "ambos" else "contestação", "caso-semente, fora do corpus: conforme"] for r in sem], nota=r"A obra \cite{muhlroth2023kunstliche} conta como uma unidade com outras três do mesmo autor, fora das contagens. $^\dagger$ Dívida provável: classificada só pelo resumo. n.d.: não descrito. Prescrita: proposta pela obra, não observada em uso.")
# 4 Futures Wheel
n = defaultdict(lambda: ["", set(), ""])
for r in rd(O/"fw_final_v09.csv"): n[r["no"]][0] = r["rotulo"].replace("[inferência] ", ""); n[r["no"]][2] = r["pai"]; n[r["no"]][1] |= {r["obra_ordem"]} - {""}
tab("fw", "Nós da \\emph{Futures Wheel} e obras que os sustentam", f"l{P('11.2cm')}{P('4.6cm')}", ["Nó", "Consequência", "Sustentação"], [[k, esc(v[0]), cit(sorted(v[1], key=kO)) if v[1] else "inferência de " + v[2].replace("+", " e ")] for k, v in n.items()])
# 5 Indicadores e governança
I = [("I1", "Agentes autônomos testados além da varredura", "217", ""), ("I2", "Painéis de LLMs usados de forma prospectiva, e não só em validação retrospectiva", "177 124 12", ""), ("I3", "Fluxos de ponta a ponta que propõem dispensar especialistas", "146 5", ""), None,
     ("I4", "Bases públicas de sinais fracos validados \\emph{a posteriori}", "53", ""), ("I5", "Protocolos de auditoria antes da implantação", "177", ""), ("I6", "Relato do esforço de verificação e de retrabalho", "217", ""), ("I7", "Rastreabilidade à fonte como requisito do artefato", "168", ",rohrbeck2026futures"), ("I8", "Relato de \\emph{recall} na triagem", "23", ""), None,
     ("A1", "Consenso entre modelos usado como validação", "146 29", ""), ("A2", "Validação contra um único especialista", "124", ""), ("A3", "Agente que altera a lógica de decisão sem critério de verificação", "54", "")]
EX = {"I1": "Capacidade agêntica", "I4": "Maturidade da verificação", "A1": "Deriva para C3"}
tab("indicadores", "Indicadores de transição e alertas de deriva", f"{P('1.7cm')}l{P('3.5cm')}{P('1.4cm')}", ["Eixo", "Id.", "Sinal observável", "Obras"], [None if x is None else [EX.get(x[0], ""), x[0], x[1], cit(x[2].split()).replace("}", x[3]+"}")] for x in I], larga=False)
tab("governanca_uc", "Gatilhos de governança para a universidade corporativa", f"{P('2.6cm')}{P('4.6cm')}{P('6.6cm')}{P('2.4cm')}", ["Grupo", "Sinais", "Ação da UC", "Fases"], [["Autorização (I4 a I8)", "bases validadas, auditoria prévia, esforço de verificação medido, rastreabilidade, \\emph{recall}", "admitir nível maior só quando o sinal estiver presente no próprio processo", "F2, F4, F9 e a parte recorrente de F3"], ["Pressão (I1 a I3)", "agentes além da varredura, painéis de LLMs, fluxos sem especialistas", "revisar a política de delegação; o sinal não autoriza delegar mais", "todas"], ["Bloqueio (A1 a A3)", "consenso entre modelos, um só especialista, agente que muda a decisão", "conter e voltar ao teto da matriz", "F3, F5, F7, F8"]])
# 6 Delphi
IT = [f"F{i}" for i in range(1, 10)] + [f"C{i}" for i in range(1, 5)]; R = {r: {x["item"]: x for x in rd(A/f"R{r}_v01/a_consenso_global.csv")} for r in (1, 2, 3)}
f1 = lambda x, d=1: f"{float(x):.{d}f}".replace(".", ","); med = lambda x: f1(x, 0) if float(x) == int(float(x)) else f1(x, 2).rstrip("0")
ST = {"consenso_concorda": "concorda", "consenso_discorda": "discorda", "sem_consenso": "sem consenso"}; fx = lambda p, k: {(r[k], r["item"]): r for r in rd(p)}
FA, RI = fx(A/"R3_v01/b_por_familia.csv", "familia"), fx(A/"R3_v01/e_por_rigidez.csv", "rigidez"); NF, NR = {"cla": "Claude", "gpt": "GPT", "gem": "Gemini"}, {"mal": "maleável", "int": "intermediário", "dur": "linha-dura"}
rows, cs = [], []
for it in IT:
    alvo = R[3][it]["status_70"]; dif = [NF[k] for k in NF if FA[k, it]["status_70"] != alvo] + [NR[k] for k in NR if RI[k, it]["status_70"] != alvo]
    sens = "não" if len({R[3][it][f"status_{q}"] for q in (70, 75, 80)}) == 1 else "sim"
    if it == "C1": rows.append(None)
    rows.append([it] + [y for r in (1, 2, 3) for y in (f"{med(R[r][it]['mediana'])} ({med(R[r][it]['iqr'])})", f1(float(R[r][it]["p45"])*100))] + [ST[alvo], sens, ", ".join(dif) or "--"])
    cs.append(dict(item=it, **{f"R{r}_{k}": R[r][it][k] for r in (1, 2, 3) for k in ("mediana", "iqr", "p45", "p12", "status_70")}, muda_com_limiar_75_ou_80=sens, subgrupos_com_status_diferente="; ".join(dif)))
tab("delphi", "AI Delphi sintético: resultado por item (72 painelistas por rodada)", f"l rr rr rr l c {P('3.6cm')}", ["Item", "R1 med. (IQR)", r"\% 4--5", "R2 med. (IQR)", r"\% 4--5", "R3 med. (IQR)", r"\% 4--5", "Consenso na R3", "Sensível", "Subgrupos com resultado diferente"], rows, tam=r"\scriptsize",
    nota=r"F1 a F9: concordância com o teto da fase. C1 a C4: plausibilidade do cenário até 2035. Consenso: ao menos 70\% de notas 4--5 (ou 1--2) e IQR de até 1. Sensível: o resultado muda com limiar de 75\% ou 80\%. O painel é todo de LLMs e não valida a matriz.")
with open(O/"tabela_delphi_v01.csv", "w", encoding="utf-8", newline="") as f: w = csv.DictWriter(f, fieldnames=list(cs[0]), lineterminator="\n"); w.writeheader(); w.writerows(cs)
# 7 Uso de IA
tab("uso_ia", "Uso de IA neste estudo", f"{P('3.2cm')}{P('2.8cm')}{P('4.4cm')}{P('4.0cm')}c", ["Etapa", "Modelo", "O que a IA fez", "O que o autor decidiu", "Nível"], [
 ["Triagem de 1.667 resumos da busca e de 71 e 966 das duas rodadas de \\emph{snowballing} (F2)", "GPT-6.2 Sol, perfil @3 congelado", "classificou em incluir, excluir ou revisão manual", "critérios, validação cega (n = 60) e revisão de todos os encaminhados", "2"],
 ["Revisão dos 265 encaminhados", "Claude Sonnet; GPT-6.2 Sol (High)", "Claude gerou fichas e sugestão de relevância, visíveis ao autor junto com a decisão do @3; GPT deu parecer em paralelo", "decisão final sobre cada registro, salvo a obra 124, delegada ao Claude com direito a veto", "1"],
 ["Auditoria de 60 excluídos", "GPT-6.2 Sol (High)", "parecer paralelo, não visto pelo autor antes de decidir", "julgamento cego e decisão final", "1"],
 ["Checagem de robustez da seleção", "Claude Sonnet 5.5", "parecer cego sobre 60 auditados e 254 encaminhados", "manteve o corpus em 52 obras, antes do \\emph{snowballing} ampliado", "1"],
 ["Segundo parecer sobre 172 registros do \\emph{snowballing}", "GPT 6.3 Astra (esforço \\emph{light})$^\\ddagger$", "parecer de apoio, não visto pelo autor antes de decidir$^\\ddagger$", "decisão final, por leitura rápida", "1"],
 ["Classificação das 114 obras do \\emph{snowballing}", "Claude", "propôs fase, nível, mecanismo e veredito, só pelo resumo", "aceitou as propostas em conjunto, sem alteração", "2"],
 ["Extração, matriz, síntese, \\emph{Futures Wheel} e cenários (F4 a F7)", "Claude", "organizou evidências e propôs classificações", "aprovou regras, vereditos e eixos", "1"],
 ["AI Delphi (F7, nível 2 de propósito)", "Claude Sonnet 5.5, GPT-6.2 Sol, Gemini 4 Carbon", "responderam como 72 painelistas sintéticos", "protocolo e critérios fixados antes da R1", "2"],
 ["Organização de comentários e de tópicos", "Gemini 4 Neon; Gemini 4 Hydrogen$^\\ddagger$", "organizou a redação dos comentários da revisão e agrupou os 172 registros por tópico", "todas as decisões", "1"]], nota="Nível na matriz de delegação deste artigo. A obra 124 ficou em dúvida para o autor pelo resumo e entrou pela leitura do texto completo. $^\\ddagger$ Por declaração do autor.")
# 8 Lista completa do corpus (material suplementar)
TI = {r["ordem"]: " ".join(esc(r["titulo"]).replace("_", r"\_").replace("#", r"\#").split()) for r in rd(O/"extracao_165_v01.csv")}
VN = dict(V); lin = [" & ".join([r["ordem"], cit([r["ordem"]]), TI[r["ordem"]], r["fases"].replace(";", ", ").replace("—", "--"), "texto completo" if r["ordem"] in FT else "resumo", VN[r["veredito"]].lower()]) + r" \\" for r in sorted(co, key=lambda r: kO(r["ordem"]))]
hd = r"\toprule" + "\n" + " & ".join(rf"\textbf{{{h}}}" for h in ("Ordem", "Obra", "Título", "Fases", "Base", "Veredito")) + r" \\" + "\n" + r"\midrule"
(G/"tab_corpus.tex").write_text("% Gerada por levantamento/montar_tabelas_v03.py. Material suplementar, em uma coluna (longtable).\n{\\scriptsize\n\\begin{longtable}{rl>{\\raggedright\\arraybackslash}p{7.4cm}>{\\raggedright\\arraybackslash}p{2.2cm}ll}\n\\caption{Corpus: 165 obras}\\label{tab:corpus}\\\\\n" + hd + "\n\\endfirsthead\n" + hd + "\n\\endhead\n\\bottomrule\n\\endfoot\n" + "\n".join(lin) + "\n\\end{longtable}}\n", encoding="utf-8")
# 9 Cenários (RC3-A)
K = defaultdict(list); [K[r["cenario"]].append(r) for r in rd(O/"cenarios_2035_v01.csv")]; FI = [f"F{i}" for i in range(1, 10)]; cr = []
for c_, rs in K.items():
    m = {r["fase"]: r for r in rs}; dv = [f for f in FI if m[f]["divida"] == "true"]; alta = m["F1"]["maturidade_verificacao"] == "alta"
    cr += [[f"{c_}. {m['F1']['nome']}", m["F1"]["capacidade_agentica"], m["F1"]["maturidade_verificacao"], "provável"] + [m[f]["nivel_provavel"] for f in FI] + [", ".join(dv) or "nenhuma"], ["", "", "", "teto"] + ["3*" if alta and f in ("F2", "F4", "F9") else m[f]["nivel_admissivel"] for f in FI] + [""]] + ([None] if c_ != "C4" else [])
tab("cenarios", "Cenários de delegação para 2035: nível provável e teto por fase", P('2.5cm')+P('1.5cm')+P('1.6cm')+r"l*{9}{@{\hspace{6pt}}c@{\hspace{6pt}}}"+P('2.3cm'), ["Cenário", "Capacidade agêntica", "Verificação", "Nível"] + FI + ["Fases com dívida"], cr, nota="Dívida: nível provável acima do teto. Com verificação madura, o teto de F3 sobe para 2, porque parte da fase ganha referência. 3*: nível 3 só em subtarefa mecânica e conferível.")
# 10 Grupos (RC1-A). As 41 seguem o plano do Cap. IV; as 11 novas são proposta de 26/12
NG = {"G1": "Prospecção de competências sob mudança tecnológica", "G2": "Varredura, sinais fracos e análise de tendências (F2 a F4)", "G3": "Cenários, modelagem participativa e Delphi (F5 a F7)", "G4": "Fluxos híbridos de ciclo completo", "G5": "Revisões, \\emph{benchmarks}, previsão computacional e outros estudos transversais", "G6": "Oportunidade, convergência e previsão tecnológica com patentes e artigos"}
GR = {k: [r["ordem"] for r in rd(O/"grupos_corpus_v02.csv") if r["grupo"] == k] for k in NG}; al = [o for v in GR.values() for o in v]; assert len(al) == 165 and set(al) == {r["ordem"] for r in co}
tab("grupos_corpus", "Grupos temáticos das 165 obras", f"{P('7.6cm')}cccc", ["Grupo", "Busca e auditoria", "\\emph{Snowballing}", "Total", "Texto completo"], [[f"{k}. {n}", *q_(GR[k])] for k, n in NG.items()], nota="As 52 obras da busca e da auditoria foram agrupadas pelo plano do artigo; as 113 do \\emph{snowballing}, por regra (proposta) de palavras-chave e fases. Nenhuma das 52 primeiras trata de universidade corporativa.")
# 11 Validação 3x3
import json
X = Path("levantamento/execucoes/validacao_cega_v01"); J = {r["doi"].lower() or r["titulo"]: r["julgamento_joao(include|exclude|manual_review)"].strip() for r in rd(X/"revisao_cega_validacao_v01_preenchida.csv")}; ct = defaultdict(int)
for l in open(next((X/"@3_selado").glob("*pilot.jsonl")), encoding="utf-8"):
    d = json.loads(l); ct[J[(d.get("doi") or "").lower() or d["title"]], d["decision"]] += 1
CT = {"include": "incluir", "exclude": "excluir", "manual_review": "revisão manual"}; assert sum(ct.values()) == 60
tab("validacao_3x3", "Validação cega da triagem (n = 60)", "lccc", ["Autor / classificador"] + list(CT.values()), [[CT[a]] + [str(ct[a, b]) for b in CT] for a in CT], larga=False, nota=r"$\\kappa$ de Cohen = 0,838; IC 95\\% por \\emph{bootstrap}: 0,640 a 1,000.".replace("\\\\", "\\"))
# 12 Strings: cópia da tabela do artigo v01
mt = Path("monografia/artigo_v01/secoes/metodologia.tex").read_text(encoding="utf-8"); k0 = mt.rindex(r"\begin{table}", 0, mt.index(r"\label{tab:strings}")); (G/"tab_strings.tex").write_text(mt[k0:mt.index(r"\end{table}", k0)+len(r"\end{table}")]+"\n", encoding="utf-8")
print({v: len(x) for v, x in g.items()}, len(FT), sorted(p.name for p in G.iterdir()))
