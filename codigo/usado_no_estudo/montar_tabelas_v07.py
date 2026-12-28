#!/usr/bin/env python3
"""Tabelas, mapa 2x2 e Futures Wheel da v07 que dependem da classificação (insumos v11). Parte das tabelas da v04.
As tabelas do Delphi e da auditoria não mudam; as demais são ajustadas à mão em artigo_v07/tabelas.
Rodar por último: a coluna Ref. do anexo e citada_no_artigo são lidas do texto da v07.
Uso (na raiz da disciplina): python3 levantamento/montar_tabelas_v07.py"""
import re
import shutil
import textwrap
import unicodedata
from pathlib import Path

import matplotlib
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt

I = Path("outputs/insumos_artigo_v11")
V4, V5 = Path("monografia/artigo_v04/tabelas"), Path("monografia/artigo_v07/tabelas")
FIG = Path("monografia/artigo_v07/figuras")
CAB = "% Gerada por levantamento/montar_tabelas_v07.py\n"
FASES = [f"F{i}" for i in range(1, 10)]
VEREDITOS = ["conforme", "divida", "indeterminado", "nao_aplicavel"]


def ler(p):
    return pl.read_csv(p, infer_schema_length=0, encoding="utf8-lossy").with_columns(pl.all().fill_null(""))


def troca(t, a, b):
    assert t.count(a) == 1, (t.count(a), a)
    return t.replace(a, b)


co = ler(I / "sintese_casos_v12.csv").filter(pl.col("grupo") == "corpus")
S = {r["ordem"]: r for r in co.iter_rows(named=True)}
TEXTO = set(ler(I / "extracao_165_v02.csv").filter(pl.col("base") == "texto completo")["ordem"])
assert len(S) == 165


def cobre(r, f):
    return f in r["fases"].split(";")


# 1. Síntese por fase
def linha(obras):
    return [sum(r["veredito"] == v for r in obras) for v in VEREDITOS] + [len(obras)]


t = (V4 / "tab_sintese_fase.tex").read_text(encoding="utf-8").split("\n", 1)[1]
for f in FASES:
    n = " & ".join(map(str, linha([r for r in S.values() if cobre(r, f)])))
    t, k = re.subn(rf"(?m)^({f} & .*?) & \d+ & \d+ & \d+ & \d+ & \d+ ", lambda m: f"{m[1]} & {n} ", t)
    assert k == 1
t = troca(t, "38 & 18 & 87 & 22 & 165", " & ".join(map(str, linha(list(S.values())))))
(V5 / "tab_sintese_fase.tex").write_text(CAB + t, encoding="utf-8")

# 2. Síntese por via
t = (V4 / "tab_sintese.tex").read_text(encoding="utf-8").split("\n", 1)[1]
for nome, v in zip(["Conforme", "Dívida de coordenação", "Indeterminado", "Não aplicável"], VEREDITOS):
    o = [r["ordem"] for r in S.values() if r["veredito"] == v]
    n = [sum(x[0] != "E" for x in o), sum(x[0] == "E" for x in o), len(o), len(TEXTO & set(o))]
    t, k = re.subn(rf"(?m)^{nome} & .*$", lambda m: f"{nome} & " + " & ".join(map(str, n)) + r" \\", t)
    assert k == 1
t = troca(t, "Total & 52 & 113 & 165 & 12", f"Total & 52 & 113 & 165 & {len(TEXTO)}")
t = troca(t, "da outra via.}", "da outra via, por falta de descrição da verificação, e E063 e E074, porque pessoas só avaliam o método depois; O5, O44 e O54 passaram a conformes, com a leitura do texto completo.}")
(V5 / "tab_sintese.tex").write_text(CAB + t, encoding="utf-8")

# 3. Mecanismo por fase
t = (V4 / "tab_verificacao_fase.tex").read_text(encoding="utf-8").split("\n", 1)[1]
for f in FASES:
    m_ = [r["mecanismo"] for r in S.values() if cobre(r, f)]
    n = [m_.count(x) for x in ("risco", "contestacao", "ambos", "nd", "ausente")] + [len(m_)]
    t, k = re.subn(rf"(?m)^{f} & .*$", lambda m: f"{f} & " + " & ".join(map(str, n)) + r" \\", t)
    assert k == 1
(V5 / "tab_verificacao_fase.tex").write_text(CAB + t, encoding="utf-8")

# 6. Anexo do corpus: atualiza nível, classificação e marcas, sem mexer nas demais colunas
CL = {"conforme": "conforme", "divida": "dívida", "indeterminado": "indeterminado", "nao_aplicavel": "não aplicável"}
MEC = {"risco": "risco", "contestacao": "contestação", "ambos": "ambos", "nd": "não descrito", "ausente": "ausente"}
corpo = "".join(p.read_text(encoding="utf-8") for p in [*V5.parent.glob("secoes/*.tex"), *V5.glob("*.tex")] if p.name not in ("tab_anexo_corpus.tex", "tab_referencias.tex"))
CIT = {k.strip() for g in re.findall(r"\\cite\{([^}]*)\}", corpo) for k in g.split(",")}
out, vistos, citadas = [], 0, set()
for l in (V4 / "tab_anexo_corpus.tex").read_text(encoding="utf-8").split("\n")[1:]:
    m = re.match(r"([OE])(\d+)\*? & ", l)
    if m:
        o = m[2] if m[1] == "O" else "E" + m[2]
        r, c = S[o], l.split(" & ")
        if o == "44":
            c[1] = troca(c[1], "2024", "2025")  # ano do depósito, igual ao da bibliografia
        assert len(c) == 10 and c[4] == r["fases"].replace(";", ", ").replace("—", "--"), l
        c[5] = r["nivel_obs"].replace(";", ", ").replace("-", "--").replace("nd", "n.d.") or "--"
        marca = r"$^\ddagger$" if r["desempate"] else ""
        if r["veredito"] == "divida":
            marca = r"$^\S$" if "inferência" in r["condicao_divida"] else ""
        c[6] = MEC[r["mecanismo"]]
        c[7] = CL[r["veredito"]] + marca
        c[8] = "texto" if o in TEXTO else r"resumo$^\P$" if r["leitura_integral"] else "resumo"
        if r["chave"] in CIT:
            assert r["leitura_integral"], ("citada sem leitura integral", o)
            citadas.add(o)
        c[9] = (rf"\cite{{{r['chave']}}}" if o in citadas else "") + r" \\"
        l = " & ".join(c)
        vistos += 1
    out.append(l)
assert vistos == 165
t = "\n".join(out)
t = troca(t, "Base: material em que a classificação se apoia.", r"Base: material em que a classificação se apoia; $^\P$: obra lida por inteiro depois, sem mudança na classificação; as ressalvas da leitura estão no repositório. A O29 saiu on-line em 2025, em volume de 2026.")
(V5 / "tab_anexo_corpus.tex").write_text(CAB + t, encoding="utf-8")
print("marcas do desempate:", t.count(r"indeterminado$^\ddagger$"))

# anexo em CSV, para o repositório de dados
E1 = Path("outputs/estrutura_artigo_v01")
VER = {"conforme": "conforme", "divida": "dívida de coordenação", "indeterminado": "indeterminado", "nao_aplicavel": "não aplicável"}
MAPA = set(ler(I / "mapa_2x2_v11.csv")["obra_ordem"])
linhas = []
for x in ler(E1 / "anexo_corpus_165_v01.csv").iter_rows(named=True):
    o = x["id"].lstrip("O")
    r = S[o]
    linhas.append(x | {"ano": "2025" if o == "44" else x["ano"], "nivel_observado": r["nivel_obs"], "classificacao": VER[r["veredito"]], "analise": r["justificativa"],
                       "verificacao": MEC[r["mecanismo"]], "base_da_classificacao": "texto completo" if o in TEXTO else "resumo", "confianca": r["confianca"],
                       "no_mapa_2x2": "sim" if o in MAPA else "não", "desempate": "sim" if r["desempate"] else "não",
                       "condicao_divida": r["condicao_divida"],
                       "citada_no_artigo": "sim" if o in citadas else "não", "leitura_integral": "sim" if r["leitura_integral"] else "não",
                       "ressalva_da_leitura": r["ressalva_da_leitura"]})
assert len(linhas) == 165
pl.DataFrame(linhas).write_csv(I / "anexo_corpus_165_v04.csv")
shutil.copyfile(E1 / "refs_corpus_anexo.bib", I / "refs_corpus_anexo.bib")
(I / "figuras").mkdir(exist_ok=True)
for n in ("bibliometria", "delphi", "prisma"):
    shutil.copyfile(f"outputs/insumos_artigo_v09/figuras/fig_{n}.png", I / f"figuras/fig_{n}.png")

# 7. Fig. 3 (mapa 2x2) com os IDs do anexo
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral"], "font.size": 7.5, "pdf.fonttype": 42})
ROT = {m[1]: m[2] for m in re.finditer(r"(?m)^([OE]\d+)\*? & (.*?) & ", t)}


def uni(x):
    ac = {"'": "\u0301", "`": "\u0300", '"': "\u0308", "~": "\u0303", "^": "\u0302"}
    x = re.sub(r"\\(['`\"~^])\{?(\w)\}?", lambda m: unicodedata.normalize("NFC", m[2] + ac[m[1]]), x)
    return re.sub(r"[{}]", "", x)


M = ler(I / "mapa_2x2_v11.csv")
ps, nl = 5.8, {"rob": 8, "fra": 11}
h = {k: 9 + ps * v for k, v in nl.items()}
T = h["rob"] + h["fra"] + 10
fm = ["STIXGeneral", "DejaVu Sans"]
f, a = plt.subplots(figsize=(7.16, (T + 13) * 5.05 / 151))
f.subplots_adjust(0, 0, 1, 1)
a.set_xlim(0, 200.6)
a.set_ylim(-9, T)
a.axis("off")
cont = {}
for d, x, nd in (("comp", 6, "Decisão ou validação humana"), ("alta", 104, "Delegação alta")):
    for v, y, nv in (("rob", 9 + h["fra"], "verificação com procedimento"), ("fra", 5, "verificação declarada ou ausente")):
        s = M.filter((pl.col("delegacao") == d) & (pl.col("verificacao") == v))["obra_ordem"].to_list()
        ids = {o: o if o[0] == "E" else "O" + o for o in s}
        s.sort(key=lambda o: uni(ROT[ids[o]]))
        assert len(s) <= 2 * nl[v]
        cont[d, v] = (len(s), sum(S[o]["veredito"] == "divida" for o in s))
        a.add_patch(plt.Rectangle((x, y), 96, h[v], fc="white", ec="black", lw=.7))
        a.text(x + 48, y + h[v] - 4, f"{nd}, {nv} (n = {len(s)})", ha="center", va="center", fontsize=7.2, fontweight="bold")
        for i, o in enumerate(s):
            dv = S[o]["veredito"] == "divida"
            a.text(x + 2 + 48 * (i // nl[v]), y + h[v] - 10.5 - ps * (i % nl[v]),
                   ("■ " if dv else "□ ") + ids[o] + ("*" if o[0] == "E" else "") + " " + uni(ROT[ids[o]]),
                   fontsize=7, va="center", fontweight="bold" if dv else "normal", family=fm)
ar = dict(arrowstyle="-|>", lw=.7, color="black")
a.annotate("", xy=(200, 1.5), xytext=(6, 1.5), arrowprops=ar)
a.text(103, -1.8, "autonomia da IA em relação à validação humana", ha="center", va="center")
a.annotate("", xy=(3, T - 1), xytext=(3, 5), arrowprops=ar)
a.text(-.5, T / 2, "robustez da verificação", rotation=90, ha="center", va="center")
a.text(103, -6.8, "■ em negrito: obra com dívida de coordenação     □: obra conforme     *: obra vinda do snowballing",
       ha="center", va="center", fontsize=7.2, family=fm)
f.savefig(FIG / "fig_mapa_2x2.pdf", bbox_inches="tight", pad_inches=.02)
f.savefig(I / "figuras/fig_mapa_2x2.png", dpi=300, bbox_inches="tight", pad_inches=.02)
print("mapa (obras, dívidas):", cont, sum(x for x, _ in cont.values()))


# 8. Futures Wheel
from termos_en import en

L = {"C": "Delegação de etapas\nda prospecção à IA", "N1": "Mais cobertura e volume", "N2": "Menos esforço humano em varredura, triagem e modelagem", "N3": "Humano passa de executor a validador e sintetizador", "N4": "Demanda por verificação explícita", "N5": "Qualidade e viés das saídas",
 "N1a": "Mais cenários, sem mais diversidade de futuros", "N1b": "Agentes: consequências mais sistêmicas; especialistas: menos riscos", "N2a": "Ganho de esforço ainda teórico ou preliminar", "N3a": "O trabalho decisivo migra para a síntese", "N3b": "Novas competências do futurista", "N4a": "Referência de verificação frágil", "N4b": "Esforço de verificação passa a ser medido", "N4c": "Garantia de qualidade com processo opaco em aberto", "N5a": "Saídas plausíveis, mas desalinhadas", "N5b": "Validade interpretativa pede mais pesquisa", "N5c": "Confiança excessiva nas saídas da IA",
 "T1": "A síntese humana vira o gargalo", "T2": "Verificação de tipo risco aprova saídas plausíveis em fases de incerteza: dívida de coordenação", "T3": "Verificar e contestar viram competências a prospectar", "T4": "O custo de verificar consome o ganho de esforço"}
L = {k: en(v) for k, v in L.items()}
fw = ler(I / "fw_final_v10.csv")
nos = {r["no"]: r for r in fw.iter_rows(named=True)}
assert set(L) - {"C"} == set(nos) and all(b == "texto completo" for b in fw.filter(pl.col("obra_ordem") != "")["base_da_obra"])
P = {"C": (100, 80), "N1": (100, 113), "N2": (136, 95), "N3": (133, 54), "N4": (67, 54), "N5": (57, 93), "N1b": (74, 134), "N1a": (125, 134), "N2a": (166, 106), "N3a": (184, 70), "N3b": (144, 24), "N4a": (31, 64), "N4b": (100, 24), "N4c": (56, 24), "N5c": (24, 130), "N5b": (20, 110), "N5a": (18, 88), "T1": (184, 134), "T2": (17, 37), "T3": (124, 6), "T4": (171, 40)}
SEG = {("T2", "N5a"): ((11, 45), (11, 88)), ("T4", "N4c"): ((160, 40), (60, 28)), ("T1", "N3a"): ((184, 134), (184, 70))}  # rotas que desviam de caixas
plt.rcParams.update({"font.size": 7.5})
f, a = plt.subplots(figsize=(7.16, 5.1))
f.subplots_adjust(0, 0, 1, 1)
a.set_xlim(0, 200)
a.set_ylim(0, 142)
a.axis("off")
for n, r in nos.items():
    for p in r["pai"].split("+"):
        q = SEG.get((n, p), (P[n], P[p]))
        a.plot([q[0][0], q[1][0]], [q[0][1], q[1][1]], color="#888", lw=.7, ls="--" if n[0] == "T" else "-", zorder=1)
for n, x in L.items():
    k = "C" if n == "C" else "T" if n[0] == "T" else "1" if len(n) == 2 else "2"
    tx = x if k == "C" else "\n".join(textwrap.wrap(f"{n}. {x}", {"1": 22, "2": 24, "T": 24}[k]))
    a.text(*P[n], tx, ha="center", va="center", fontsize=7.8 if k == "C" else 7.2, color="white" if k == "C" else "black",
           fontweight="bold" if k == "C" else "normal", linespacing=1.1, zorder=3,
           bbox=dict(boxstyle="round,pad=.35", fc={"C": "#1f4e79", "1": "#b9cde0", "2": "white", "T": "#f2f2f2"}[k], ec="black", lw=.6, ls="--" if k == "T" else "-"))
f.savefig(FIG / "fig_futures_wheel.pdf", bbox_inches="tight", pad_inches=.02)
f.savefig(I / "figuras/fig_futures_wheel.png", dpi=300, bbox_inches="tight", pad_inches=.02)
plt.close("all")

# 9. Cenários 2035: tabela e figura, com nível, teto e dívida na mesma unidade (juízo principal da fase)
z = ler(I / "cenarios_2035_v02.csv")
CEN = {c: list(z.filter(pl.col("cenario") == c).iter_rows(named=True)) for c in ("C1", "C2", "C3", "C4")}
SUB = "nivel_3_em_subtarefa_mecanica"
HIP = "divida_se_nivel_3_so_em_subtarefa"
blocos = []
for c, r in CEN.items():
    assert [x["fase"] for x in r] == FASES and all((int(x["nivel_provavel"]) > int(x["teto"])) == (x["divida"] == "true") for x in r)
    d = [x["fase"] + (r"$^\dagger$" if x[HIP] == "false" else "") for x in r if x["divida"] == "true"]
    blocos.append(" & ".join([f"{c}. {r[0]['nome']}", r[0]["capacidade_agentica"], r[0]["maturidade_verificacao"], "provável", *[x["nivel_provavel"] for x in r], ", ".join(d) or "nenhuma"]) + " \\\\\n"
                  + " & ".join(["", "", "", "teto", *[x["teto"] + ("*" if x[SUB] == "admitido" else "") for x in r], ""]) + " \\\\")
t = (V4 / "tab_cenarios.tex").read_text(encoding="utf-8")
ini, fim = t.index("\\begin{table*}"), t.index("\\midrule\n") + len("\\midrule\n")
nota = (r"Dívida: nível provável acima do teto, ambos referidos ao juízo principal da fase. Com verificação madura, o teto de F3 sobe para 2, porque a parte recorrente da fase ganha referência. "
        r"*: a verificação madura dá acesso à conferência automática completa que o nível 3 exige, mas só em subtarefa mecânica e reversível; o teto da fase continua em 2. "
        r"$^\dagger$: não teria dívida se o nível 3 ficasse restrito a essas subtarefas (não se aplica a C3, sem essa conferência); C4 passaria de 8 para 5 fases. O nível provável é premissa do estudo.")
(V5 / "tab_cenarios.tex").write_text(CAB + t[ini:fim] + "\n\\midrule\n".join(blocos) + "\n\\bottomrule\n\\end{tabular}\n\\par\\vspace{2pt}\\parbox{\\linewidth}{\\scriptsize " + nota + "}\n\\end{table*}\n", encoding="utf-8")

plt.rcParams.update({"font.size": 7.5, "hatch.linewidth": .5})
f, a = plt.subplots(figsize=(7.16, 3.6))
f.subplots_adjust(0, 0, 1, 1)
a.set_xlim(-2, 201)
a.set_ylim(0, 100)
a.axis("off")
fundo = dict(fc="white", ec="none", pad=1.6)
for c, (x, y) in {"C1": (6, 7), "C2": (6, 54), "C3": (104, 7), "C4": (104, 54)}.items():
    r = CEN[c]
    n, h = (sum(q[k] == "true" for q in r) for k in ("divida", HIP))
    a.add_patch(plt.Rectangle((x, y), 96, 45, fc="white", ec="black", lw=.7))
    a.text(x + 48, y + 40.5, f"{c}. {r[0]['nome']}: dívida em {n} de 9 fases" + (f" ({h} na hipótese†)" if h != n else ""), ha="center", va="center", fontsize=8, fontweight="bold")
    for i, q in enumerate(r):
        d, s = q["divida"] == "true", q["divida"] == "true" and q[HIP] == "false"
        xx = x + 9.5 + 9.5 * i
        a.add_patch(plt.Rectangle((xx, y + 7), 8.6, 22, fc="#f2f2f2" if s else "#d9d9d9" if d else "white", ec="black", hatch="...." if s else "////" if d else None, lw=.5))
        a.text(xx + 4.3, y + 33, q["fase"] + ("†" if s else ""), ha="center", va="center")
        a.text(xx + 4.3, y + 22.5, q["nivel_provavel"], ha="center", va="center", fontsize=9.5, fontweight="bold", bbox=fundo)
        a.text(xx + 4.3, y + 12, q["teto"] + ("*" if q[SUB] == "admitido" else ""), ha="center", va="center", bbox=fundo)
    a.text(x + 5, y + 22.5, "prov.", ha="center", va="center", fontsize=7, style="italic")
    a.text(x + 5, y + 12, "teto", ha="center", va="center", fontsize=7, style="italic")
a.annotate("", xy=(200, 3), xytext=(6, 3), arrowprops=ar)
a.text(103, -.6, "capacidade agêntica", ha="center", va="center")
a.annotate("", xy=(3, 99), xytext=(3, 7), arrowprops=ar)
a.text(-.5, 53, "maturidade da verificação e da proveniência", rotation=90, ha="center", va="center")
f.savefig(FIG / "fig_cenarios_2035.pdf", bbox_inches="tight", pad_inches=.02)
f.savefig(I / "figuras/fig_cenarios_2035.png", dpi=300, bbox_inches="tight", pad_inches=.02)
