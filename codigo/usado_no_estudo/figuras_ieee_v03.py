#!/usr/bin/env python3
"""Figuras do artigo no tamanho final IEEE (3,5 ou 7,16 pol.), fonte ≥ 7 pt, legíveis em P&B. Só lê CSVs.
Uso (na raiz da disciplina): PYTHONPATH=<site-packages do pipeline> python3 levantamento/figuras_ieee_v03.py"""
import json, math, textwrap, matplotlib, polars as pl
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "STIXGeneral"], "font.size": 7.5, "axes.linewidth": .6, "pdf.fonttype": 42, "hatch.linewidth": .5, "axes.spines.top": False, "axes.spines.right": False})
O = Path("outputs/insumos_artigo_v08"); G = O/"figuras"; G.mkdir(exist_ok=True); A = Path("delphi_sintetico/analise")
rd = lambda p: pl.read_csv(p, infer_schema_length=0)
AZ, CL, CZ = "#1f4e79", "#dce6f0", "#666666"
def salva(f, n): f.savefig(G/f"{n}.pdf", bbox_inches="tight", pad_inches=.02); f.savefig(G/f"{n}.png", dpi=300, bbox_inches="tight", pad_inches=.02); plt.close(f)
def eixo(w, h, xm, ym):
    f, a = plt.subplots(figsize=(w, h)); f.subplots_adjust(0, 0, 1, 1); a.set_xlim(0, xm); a.set_ylim(0, ym); a.axis("off"); return f, a
sint = rd(O/"sintese_casos_v09.csv"); co = sint.filter(pl.col("grupo") == "corpus"); ver = dict(co.select("ordem", "veredito").iter_rows()); ori = dict(co.select("ordem", "origem").iter_rows())
# rótulos autor-ano a partir dos metadados das referências
import importlib.util, io, contextlib, re
bib = (O/"refs.bib").read_text(encoding="utf-8")
def rot(ch):
    b = re.search(r"@\w+\{"+re.escape(ch)+r",(.*?)\n\}|@\w+\{"+re.escape(ch)+r",(.*)", bib, re.S); b = b.group(1) or b.group(2)
    au = re.search(r"author\s*=\s*\{(.*?)\}\s*,\s*\n?\s*title", b, re.S).group(1).split(" and "); y = re.search(r"year\s*=\s*\{(\d{4})", b).group(1)
    s = [re.sub(r"[{}]|\\['`\"^~]", "", x.split(",")[0]).replace(r"\'o", "ó").replace(r"\~a", "ã") for x in au]
    return (s[0] if len(s) == 1 else f"{s[0]} e {s[1]}" if len(s) == 2 else f"{s[0]} et al.") + f", {y}"
ROT = {o: rot(c) for o, c in co.select("ordem", "chave").iter_rows()}

# 1. PRISMA (largura dupla): duas vias, com contagem por etapa
c = rd("levantamento/execucoes/textos_completos_v02/corpus_consolidado_v10.csv"); sn = pl.col("ordem").str.starts_with("E")
st, s2 = (dict(c.filter(q)["status_final"].value_counts().iter_rows()) for q in (~sn, sn)); dup = 41; mer = st["excluir"] - dup
fu = json.load(open("levantamento/execucoes/snowballing_v02/funil_coleta_v01.json")); cand, fora = 1076, 1353; assert fu["unicos"]-fu["antes_2020"]-fu["ja_vistos"]-fu["repetido_titulo"]-fora == cand
f, a = eixo(7.16, 5.1, 212, 146); a.set_ylim(-7, 153)
def cx(x, y, w, h, t, fc="white", ls="-", b=False): a.add_patch(plt.Rectangle((x-w/2, y-h/2), w, h, fc=fc, ec="black", lw=.7, ls=ls)); a.text(x, y, t, ha="center", va="center", fontsize=7.2, linespacing=1.15, fontweight="bold" if b else "normal")
def st_(x0, y0, x1, y1): a.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", lw=.7, color="black", shrinkA=0, shrinkB=0, mutation_scale=7), annotation_clip=False)
E_, D_, X_, Y_ = 27, 79, 137, 188
a.text(52, 149, "Via 1: busca nas bases", ha="center", fontsize=8, fontweight="bold"); a.text(161, 149, "Via 2: snowballing (1 rodada)", ha="center", fontsize=8, fontweight="bold")
cx(E_, 138, 53, 14, "58 execuções de busca em 6 bases\n(54 finais): 2.371 registros", CL)
cx(E_, 114, 53, 14, "2.104 registros únicos", CL); cx(D_, 126, 41, 10, "267 repetições removidas")
cx(E_, 90, 53, 14, "1.667 com resumo utilizável,\ntriados pelo perfil @3", CL); cx(D_, 102, 41, 10, "437 sem resumo utilizável\n(não avaliados)")
cx(E_, 63, 53, 15, "265 encaminhados à revisão humana\n(69 incluir, 196 revisão manual)", CL); cx(D_, 80, 41, 10, "1.402 excluídos pelo @3")
cx(D_, 59, 41, 16, "Auditoria: 60 de 1.354\n1 incluído, 1 dúvida,\n58 exclusões mantidas", ls="--")
cx(E_, 29, 53, 13, f"{st['incluir']} obras\n({st['incluir']-1} encaminhadas e 1 da auditoria)", "#b9cde0")
cx(D_, 33, 41, 22, f"Não incluídos: 214\n{dup} duplicatas\n{mer} excluídos por mérito\n{st['duvida']} dúvidas\n{st['adjacente']} adjacentes")
for y0, y1 in ((131, 121), (107, 97), (83, 70.5), (55.5, 35.5)): st_(E_, y0, E_, y1)
for y in (126, 102, 80): st_(E_, y, D_-20.5, y)
a.plot([E_, 56], [47.9, 47.9], "k-", lw=.7); a.plot([56, 56], [47.9, 36], "k-", lw=.7); st_(56, 36, D_-20.5, 36)
st_(D_, 75, D_, 67); a.plot([99.5, 102, 102], [59, 59, 19], "k--", lw=.7); a.plot([102, 48], [19, 19], "k--", lw=.7); st_(48, 19, 48, 22.5)
cx(X_, 138, 53, 14, "56 sementes: 3.637 vizinhos\n(referências e citantes)", CL); cx(Y_, 122, 45, 24, "2.561 fora:\n127 já vistos, 8 repetidos,\n1.073 anteriores a 2020,\n1.353 só citantes de 4 obras\nmuito citadas (custo)")
cx(X_, 106, 53, 12, "1.076 candidatos", CL); cx(Y_, 98, 45, 10, "110 sem resumo\n(não avaliados)")
cx(X_, 84, 53, 12, "966 triados pelo perfil @3", CL); cx(Y_, 75, 45, 8, "794 excluídos pelo @3")
cx(X_, 60, 53, 13, "172 encaminhados à revisão humana\n(68 incluir, 104 revisão manual)", CL); cx(Y_, 45, 45, 18, f"Não incluídos: {172-s2['incluir']}\n{s2['excluir']} excluídos, {s2['duvida']} dúvidas,\n{s2['adjacente']} adjacente,\n{s2['familia_obra_5']} na família da obra 5")
cx(X_, 29, 53, 13, f"{s2['incluir']} obras\n(incluídas só pelo resumo)", "#b9cde0")
for y0, y1 in ((131, 112), (100, 90), (78, 66.5), (53.5, 35.5)): st_(X_, y0, X_, y1)
for y in (122, 98, 75, 45): st_(X_, y, Y_-22.5, y)
cx(82, 1, 74, 13, f"{st['incluir']+s2['incluir']} obras no corpus", AZ); a.texts[-1].set_color("white"); a.texts[-1].set_fontweight("bold")
st_(E_, 22.5, 60, 7.5); st_(X_, 22.5, 104, 7.5)
assert st["incluir"]-1+dup+mer+st["duvida"]+st["adjacente"] == 265 and sum(s2.values()) == 172 and 3637-2561 == cand and 1076-110 == 966 and 966-794 == 172
salva(f, "fig_prisma")

# 2. Mapa 2x2 (largura dupla), 59 obras
m = rd(O/"mapa_2x2_v09.csv"); f, a = eixo(7.16, 5.05, 200.6, 142); a.set_ylim(-9, 142); H = {"rob": (91, 50, 7), "fra": (5, 84, 13)}
for k, x, t in ((("comp", "rob"), 6, "Decisão ou validação humana, verificação com procedimento"), (("alta", "rob"), 104, "Delegação alta, verificação com procedimento"), (("comp", "fra"), 6, "Decisão ou validação humana, verificação declarada ou ausente"), (("alta", "fra"), 104, "Delegação alta, verificação declarada ou ausente")):
    y, h, nl = H[k[1]]; s = sorted(m.filter((pl.col("delegacao") == k[0]) & (pl.col("verificacao") == k[1]))["obra_ordem"].to_list(), key=lambda o: ROT[o]); assert len(s) <= 2*nl
    a.add_patch(plt.Rectangle((x, y), 96, h, fc="white", ec="black", lw=.7)); a.text(x+48, y+h-4, f"{t} (n = {len(s)})", ha="center", va="center", fontsize=7.2, fontweight="bold")
    for i, o in enumerate(s):
        d = ver[o] == "divida"; a.text(x+2+48*(i // nl), y+h-10.5-5.8*(i % nl), ("■ " if d else "□ ")+ROT[o]+("*" if ori[o] == "snowballing v02" else ""), fontsize=7.2, va="center", fontweight="bold" if d else "normal", family=["Times New Roman", "DejaVu Sans"])
a.annotate("", xy=(200, 1.5), xytext=(6, 1.5), arrowprops=dict(arrowstyle="-|>", lw=.7, color="black")); a.text(103, -1.8, "nível de delegação", ha="center", va="center")
a.annotate("", xy=(3, 141), xytext=(3, 5), arrowprops=dict(arrowstyle="-|>", lw=.7, color="black")); a.text(-.5, 73, "robustez da verificação", rotation=90, ha="center", va="center")
a.text(103, -6.8, "■ em negrito: obra com dívida de coordenação     □: obra conforme     *: obra vinda do snowballing (sem *: busca nas bases ou auditoria)", ha="center", va="center", fontsize=7.2, family=["Times New Roman", "DejaVu Sans"]); salva(f, "fig_mapa_2x2")

# 3. Futures Wheel (largura dupla; obras de cada nó na tabela)
L = {"C": "Delegação de etapas\nda prospecção à IA", "N1": "Mais cobertura e volume", "N2": "Menos esforço humano em varredura, triagem e modelagem", "N3": "Humano passa de executor a validador e sintetizador", "N4": "Demanda por verificação explícita", "N5": "Qualidade e viés das saídas",
 "N1a": "Mais cenários, sem mais diversidade de futuros", "N1b": "Agentes: consequências mais sistêmicas; especialistas: riscos mais prováveis", "N2a": "Ganho de esforço ainda teórico ou preliminar", "N3a": "O trabalho decisivo migra para a síntese", "N3b": "Novas competências do futurista", "N4a": "Referência de verificação frágil", "N4b": "Esforço de verificação passa a ser medido", "N4c": "Garantia de qualidade com processo opaco em aberto", "N5a": "Saídas plausíveis, mas desalinhadas", "N5b": "Validade interpretativa pede mais pesquisa", "N5c": "Confiança excessiva em saídas fluentes",
 "T1": "A síntese humana vira o gargalo", "T2": "Verificação de tipo risco aprova saídas plausíveis em fases de incerteza: dívida de coordenação", "T3": "Verificar e contestar viram competências a prospectar", "T4": "O custo de verificar consome o ganho de esforço"}
from termos_en import en; L = {k: en(v) for k, v in L.items()}
fw = rd(O/"fw_final_v08.csv"); nos = {r["no"]: r for r in fw.iter_rows(named=True)}; assert set(L)-{"C"} == set(nos)
P = {"C": (100, 80), "N1": (100, 113), "N2": (136, 95), "N3": (133, 54), "N4": (67, 54), "N5": (57, 93), "N1b": (74, 134), "N1a": (125, 134), "N2a": (166, 106), "N3a": (184, 70), "N3b": (144, 24), "N4a": (31, 64), "N4b": (100, 24), "N4c": (56, 24), "N5c": (24, 130), "N5b": (20, 110), "N5a": (18, 88), "T1": (184, 134), "T2": (17, 37), "T3": (124, 6), "T4": (171, 40)}
SEG = {("T2", "N5a"): ((11, 45), (11, 88)), ("T4", "N4c"): ((160, 40), (60, 28)), ("T1", "N3a"): ((184, 134), (184, 70))}  # rotas que desviam de caixas
base = {n: any(r["base_da_obra"] == "texto completo" for r in fw.filter(pl.col("no") == n).iter_rows(named=True)) for n in nos}
f, a = eixo(7.16, 5.1, 200, 142)
for n, r in nos.items():
    for p in (r["pai"].split("+")):
        q = SEG.get((n, p), (P[n], P[p])); a.plot([q[0][0], q[1][0]], [q[0][1], q[1][1]], color="#888", lw=.7, ls="--" if n[0] == "T" else "-", zorder=1)
for n, t in L.items():
    k = "C" if n == "C" else "T" if n[0] == "T" else "1" if len(n) == 2 else "2"; w = {"C": 99, "1": 22, "2": 24, "T": 24}[k]
    tx = t if k == "C" else n + ("" if k == "T" or base[n] else "†") + ". " + t
    a.text(*P[n], tx if k == "C" else "\n".join(textwrap.wrap(tx, w)), ha="center", va="center", fontsize=7.8 if k == "C" else 7.2, color="white" if k == "C" else "black", fontweight="bold" if k == "C" else "normal", linespacing=1.1, zorder=3,
        bbox=dict(boxstyle="round,pad=.35", fc={"C": AZ, "1": "#b9cde0", "2": "white", "T": "#f2f2f2"}[k], ec="black", lw=.6, ls="--" if k == "T" else "-"))
salva(f, "fig_futures_wheel")

# 4. Cenários 2035 (largura dupla)
z = rd(O/"cenarios_2035_v01.csv"); f, a = eixo(7.16, 3.6, 200, 100); PQ = {"C1": (6, 7), "C2": (6, 54), "C3": (104, 7), "C4": (104, 54)}
for cid, (x, y) in PQ.items():
    s = z.filter(pl.col("cenario") == cid); n = s["nome"][0]; nd = (s["divida"] == "true").sum()
    a.add_patch(plt.Rectangle((x, y), 96, 45, fc="white", ec="black", lw=.7)); a.text(x+48, y+40.5, f"{cid}. {n}: dívida em {nd} de 9 fases", ha="center", va="center", fontsize=8, fontweight="bold")
    for i, r in enumerate(s.iter_rows(named=True)):
        d = r["divida"] == "true"; xx = x+9.5+9.5*i
        a.add_patch(plt.Rectangle((xx, y+7), 8.6, 22, fc="#d9d9d9" if d else "white", ec="black", hatch="////" if d else None, lw=.5))
        b = dict(fc="white", ec="none", pad=.8); a.text(xx+4.3, y+33, r["fase"], ha="center", va="center"); a.text(xx+4.3, y+22.5, r["nivel_provavel"], ha="center", va="center", fontsize=9.5, fontweight="bold", bbox=b)
        a.text(xx+4.3, y+12, "3*" if s["maturidade_verificacao"][0] == "alta" and r["fase"] in ("F2", "F4", "F9") else r["nivel_admissivel"], ha="center", va="center", bbox=b)
    a.text(x+5, y+22.5, "prov.", ha="center", va="center", fontsize=7, style="italic"); a.text(x+5, y+12, "teto", ha="center", va="center", fontsize=7, style="italic")
a.annotate("", xy=(200, 3), xytext=(6, 3), arrowprops=dict(arrowstyle="-|>", lw=.7, color="black")); a.text(103, -.6, "capacidade agêntica", ha="center", va="center")
a.annotate("", xy=(3, 99), xytext=(3, 7), arrowprops=dict(arrowstyle="-|>", lw=.7, color="black")); a.text(-.5, 53, "maturidade da verificação e da proveniência", rotation=90, ha="center", va="center"); salva(f, "fig_cenarios_2035")

# 5. Bibliometria (largura dupla): ano de publicação da referência, por via
bi = rd(O/"bibliometria_v08.csv"); assert bi.height == 165; assert all(int(ROT[o][-4:]) == int(y) for o, y in bi.select("ordem", "ano_referencia").iter_rows())
kw = rd(O/"bibliometria_palavras_chave_v08.csv").with_columns(pl.col("len").cast(pl.Int64)).head(8).reverse(); xs = [str(x) for x in range(2020, 2027)]
yd = {q: dict(bi.filter(pl.col("origem") == q)["ano_referencia"].value_counts().iter_rows()) for q in ("busca e auditoria", "snowballing v02")}; h1, h2 = ([yd[q].get(x, 0) for x in xs] for q in yd); assert sum(h1)+sum(h2) == 165
f, a = plt.subplots(1, 2, figsize=(7.16, 2.1), gridspec_kw=dict(width_ratios=[1, 1.05], wspace=.55))
a[0].bar(xs, h1, color=AZ, width=.65, label="busca e auditoria (52)"); b = a[0].bar(xs, h2, bottom=h1, color="#8fb0d0", ec=AZ, hatch="///", lw=.5, width=.65, label="snowballing (113)"); a[0].bar_label(b, labels=[str(p+q) for p, q in zip(h1, h2)], fontsize=7.5, padding=1); a[0].legend(fontsize=7, frameon=False, loc="upper left", bbox_to_anchor=(0, 1.0)); a[0].set_title("(a) Ano de publicação (n = 165)", fontsize=8); a[0].set_ylim(0, 62)
b = a[1].barh(kw["k"], kw["len"], color=AZ, height=.6); a[1].bar_label(b, fontsize=7.5, padding=1.5); a[1].set_title("(b) Palavras-chave atribuídas pelo OpenAlex", fontsize=8)
for q in a: q.tick_params(length=2, width=.5)
a[0].set_yticks([]); a[0].spines["left"].set_visible(False); a[1].set_xticks([]); a[1].spines["bottom"].set_visible(False); salva(f, "fig_bibliometria"); yr = h1, h2

# 6. AI Delphi (largura dupla): convergência e dependência da composição do painel
IT = [f"F{i}" for i in range(1, 10)]+[f"C{i}" for i in range(1, 5)]
R = {r: {x["item"]: float(x["p45"])*100 for x in rd(A/f"R{r}_v01/a_consenso_global.csv").iter_rows(named=True)} for r in (1, 2, 3)}
fa = rd(A/"R3_v01/b_por_familia.csv"); ri = rd(A/"R3_v01/e_por_rigidez.csv")
f, a = plt.subplots(1, 2, figsize=(7.16, 2.75), gridspec_kw=dict(width_ratios=[1, 1.12], wspace=.16)); yy = {it: 12-i for i, it in enumerate(IT)}
for it in IT: a[0].plot([min(R[r][it] for r in R), max(R[r][it] for r in R)], [yy[it]]*2, color="#bbb", lw=1, zorder=1)
for r, mk, fc in ((1, "o", "white"), (2, "s", "#8fb0d0"), (3, "D", AZ)): a[0].scatter([R[r][i] for i in IT], [yy[i]+(2-r)*.24 for i in IT], marker=mk, s=13, fc=fc, ec=AZ, lw=.7, zorder=2+r, label=f"R{r}", clip_on=False)
a[0].axvline(70, color="black", lw=.7, ls="--"); a[0].text(69, 12.75, "limiar de 70%", ha="right", fontsize=7); a[0].set_yticks(list(yy.values()), list(yy)); a[0].set_xlim(0, 100); a[0].set_ylim(-.6, 13.3); a[0].set_xlabel("% de notas 4 e 5"); a[0].legend(loc="center left", bbox_to_anchor=(.02, .5), fontsize=7.5, frameon=False, handletextpad=.2); a[0].set_title("(a) Concordância por rodada (72 painelistas)", fontsize=8); a[0].tick_params(length=2, width=.5)
cols = [("familia", "cla", "Claude"), ("familia", "gpt", "GPT"), ("familia", "gem", "Gemini"), ("rigidez", "mal", "maleável"), ("rigidez", "int", "interm."), ("rigidez", "dur", "linha-dura")]
from matplotlib.colors import LinearSegmentedColormap as LS
cm = LS.from_list("az", ["#ffffff", "#dce6f0", "#1f4e79"]); linhas = []
for j, (k, v, _) in enumerate(cols):
    d = (fa if k == "familia" else ri).filter(pl.col(k) == v); assert d.height == 13
    for r in d.iter_rows(named=True):
        p = float(r["p45"])*100; x = j+(.25 if j > 2 else 0); s = r["status_70"]; mk = "" if s == "consenso_concorda" else ("–" if s == "consenso_discorda" else "×")
        a[1].add_patch(plt.Rectangle((x, yy[r["item"]]-.5), .96, .94, fc=cm(p/100), ec="none")); a[1].text(x+.48, yy[r["item"]], f"{p:.0f}".replace(".", ",")+(" "+mk if mk else ""), ha="center", va="center", fontsize=7.2, color="white" if p > 72 else "black")
a[1].set_xlim(0, 6.25); a[1].set_ylim(-.6, 13.3); a[1].set_yticks(list(yy.values()), list(yy)); a[1].set_xticks([j+.48+(.25 if j > 2 else 0) for j in range(6)], [c[2] for c in cols]); a[1].tick_params(length=0); [s.set_visible(False) for s in a[1].spines.values()]
a[1].text(1.5, 12.75, "família de modelo", ha="center", fontsize=7); a[1].text(4.75, 12.75, "rigidez da persona", ha="center", fontsize=7); a[1].set_title("(b) % de notas 4 e 5 na R3, por subgrupo (n = 24)", fontsize=8); salva(f, "fig_delphi")
print(yr, kw.rows(), st, s2)
