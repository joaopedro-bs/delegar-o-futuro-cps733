#!/usr/bin/env python3
"""Tabelas e Fig. 3 da v04 que dependem da classificação (insumos v09), do Delphi e da auditoria.
As demais tabelas de artigo_v04/tabelas vêm da v03 com ajustes de texto feitos à mão e não são tocadas aqui.
Uso (na raiz da disciplina): python3 levantamento/montar_tabelas_v04.py"""
import json
import re
import shutil
import unicodedata
from pathlib import Path

import matplotlib
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt

I, D = Path("outputs/insumos_artigo_v09"), Path("delphi_sintetico/analise")
V3, V4 = Path("monografia/artigo_v03/tabelas"), Path("monografia/artigo_v04/tabelas")
FIG = Path("monografia/artigo_v04/figuras")
CAB = "% Gerada por levantamento/montar_tabelas_v04.py\n"
FASES = [f"F{i}" for i in range(1, 10)]
VEREDITOS = ["conforme", "divida", "indeterminado", "nao_aplicavel"]


def ler(p):
    return pl.read_csv(p, infer_schema_length=0, encoding="utf8-lossy").with_columns(pl.all().fill_null(""))


def troca(t, a, b):
    assert t.count(a) == 1, (t.count(a), a)
    return t.replace(a, b)


def pct(x):
    return f"{float(x) * 100:.1f}".replace(".", ",")


def num(x):
    return f"{float(x):g}".replace(".", ",")


co = ler(I / "sintese_casos_v10.csv").filter(pl.col("grupo") == "corpus")
S = {r["ordem"]: r for r in co.iter_rows(named=True)}
TEXTO = set(ler(I / "extracao_165_v01.csv").filter(pl.col("base") == "texto completo")["ordem"])
assert len(S) == 165


def cobre(r, f):
    return f in r["fases"].split(";")


# 1. Síntese por fase
def linha(obras):
    return [sum(r["veredito"] == v for r in obras) for v in VEREDITOS] + [len(obras)]


t = (V3 / "tab_sintese_fase.tex").read_text(encoding="utf-8")
for f in FASES:
    n = " & ".join(map(str, linha([r for r in S.values() if cobre(r, f)])))
    t, k = re.subn(rf"(?m)^({f} & .*?) & \d+ & \d+ & \d+ & \d+ & \d+ ", lambda m: f"{m[1]} & {n} ", t)
    assert k == 1
t = troca(t, "41 & 18 & 84 & 22 & 165", " & ".join(map(str, linha(list(S.values())))))
(V4 / "tab_sintese_fase.tex").write_text(CAB + t, encoding="utf-8")

# 2. Síntese por via
t = (V3 / "tab_sintese.tex").read_text(encoding="utf-8").split("\n", 1)[1]
for nome, v in zip(["Conforme", "Dívida de coordenação", "Indeterminado", "Não aplicável"], VEREDITOS):
    o = [r["ordem"] for r in S.values() if r["veredito"] == v]
    n = [sum(x[0] != "E" for x in o), sum(x[0] == "E" for x in o), len(o), len(TEXTO & set(o))]
    t, k = re.subn(rf"(?m)^{nome} & .*$", lambda m: f"{nome} & " + " & ".join(map(str, n)) + r" \\", t)
    assert k == 1
t = troca(t, "sem alteração.}", "sem alteração. Depois, E018 e E086 passaram a indeterminadas, assim como a O20, da outra via.}")
(V4 / "tab_sintese.tex").write_text(CAB + t, encoding="utf-8")

# 3. Mecanismo por fase
t = (V3 / "tab_verificacao_fase.tex").read_text(encoding="utf-8")
for f in FASES:
    m_ = [r["mecanismo"] for r in S.values() if cobre(r, f)]
    n = [m_.count(x) for x in ("risco", "contestacao", "ambos", "nd", "ausente")] + [len(m_)]
    t, k = re.subn(rf"(?m)^{f} & .*$", lambda m: f"{f} & " + " & ".join(map(str, n)) + r" \\", t)
    assert k == 1
(V4 / "tab_verificacao_fase.tex").write_text(CAB + t, encoding="utf-8")

# 4. Delphi, com a parcela de discordância em cada rodada
R = [{r["item"]: r for r in ler(D / f"R{i}_v01/a_consenso_global.csv").iter_rows(named=True)} for i in (1, 2, 3)]
t = (V3 / "tab_delphi.tex").read_text(encoding="utf-8").split("\n", 1)[1]
t = troca(t, "{l rr rr rr l c >{\\raggedright\\arraybackslash}p{3.6cm}}", "{l rrr rrr rrr l c >{\\raggedright\\arraybackslash}p{2.1cm}}")
t = troca(t, "\\scriptsize\n", "\\scriptsize\n\\setlength{\\tabcolsep}{4pt}\n")
i, j = t.index("\\toprule\n") + 9, t.index("\\midrule\n")
t = t[:i] + (
    " & " + " & ".join(rf"\multicolumn{{3}}{{c}}{{\textbf{{R{k}}}}}" for k in (1, 2, 3)) + r" & & & \\" + "\n"
    r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}" + "\n"
    r"\textbf{Item} & " + " & ".join([r"\textbf{Med. (IQR)} & \textbf{\% 4--5} & \textbf{\% 1--2}"] * 3)
    + r" & \textbf{Consenso na R3} & \textbf{Sensível} & \textbf{Subgrupos com resultado diferente} \\" + "\n"
) + t[j:]
for item in R[0]:
    velha = re.search(rf"(?m)^{item} & .*$", t)[0]
    fim = velha.split(" & ")[7:]
    n = " & ".join(f"{num(r[item]['mediana'])} ({num(r[item]['iqr'])}) & {pct(r[item]['p45'])} & {pct(r[item]['p12'])}" for r in R)
    for r, med, p in zip(R, velha.split(" & ")[1:7:2], velha.split(" & ")[2:7:2]):
        assert pct(r[item]["p45"]) == p and f"{num(r[item]['mediana'])} ({num(r[item]['iqr'])})" == med
    t = t.replace(velha, " & ".join([item, n] + fim))
t = troca(t, "O painel é todo de LLMs e não valida a matriz.", "O restante até 100\\% são notas 3. O painel é todo de LLMs e não valida a matriz.")
(V4 / "tab_delphi.tex").write_text(CAB + t, encoding="utf-8")

# 5. Estratos da auditoria
A = ler("levantamento/execucoes/auditoria_excludes_v01/auditoria_60_parecer_joao_v01.csv")
H = json.load(open("levantamento/execucoes/auditoria_excludes_v01/auditoria_excludes_CHAVE_v01.json", encoding="utf-8"))
TAM = {"A": H["estratos"]["A"], "B": H["estratos"]["B"], "C": H["quadro_C"]}
est = {x["id"]: x["estrato"] for x in H["itens"]}
DEC = "DECISAO_JOAO_(incluir/excluir/duvida)"
lin, tx = [], 0
for e, nome in (("A", "Incluir"), ("B", "Revisão manual"), ("C", "Excluir")):
    d = [r[DEC] for r in A.iter_rows(named=True) if est[r["id"]] == e]
    lin.append(f"{nome} & {TAM[e]:,}".replace(",", ".") + f" & {len(d)} & {d.count('incluir')} & {d.count('duvida')} \\\\")
    tx += TAM[e] * d.count("incluir") / len(d)
print("auditoria:", lin, "taxa ponderada %.2f%%" % (100 * tx / sum(TAM.values())))
(V4 / "tab_auditoria.tex").write_text(CAB + r"""\begin{table}[t]
\centering
\caption{Auditoria dos registros excluídos, por estrato}
\label{tab:auditoria}
\footnotesize
\renewcommand{\arraystretch}{1.1}
\begin{tabular}{lrrrr}
\toprule
\textbf{Perfil anterior} & \textbf{Registros} & \textbf{Auditados} & \textbf{Incluídos} & \textbf{Dúvida} \\
\midrule
""" + "\n".join(lin) + "\n\\midrule\nTotal & " + f"{sum(TAM.values()):,}".replace(",", ".") + r""" & 60 & 1 & 1 \\
\bottomrule
\end{tabular}
\par\vspace{2pt}\parbox{\linewidth}{\scriptsize Perfil anterior: decisão dada antes do @3, que excluiu todos os registros. A amostra não é proporcional aos estratos.}
\end{table}
""", encoding="utf-8")

# 6. Anexo do corpus: atualiza nível, classificação e marcas, sem mexer nas demais colunas
CL = {"conforme": "conforme", "divida": "dívida", "indeterminado": "indeterminado", "nao_aplicavel": "não aplicável"}
out, vistos = [], 0
for l in (V3 / "tab_anexo_corpus.tex").read_text(encoding="utf-8").split("\n"):
    m = re.match(r"([OE])(\d+)\*? & ", l)
    if m:
        o = m[2] if m[1] == "O" else "E" + m[2]
        r, c = S[o], l.split(" & ")
        assert len(c) == 10 and c[4] == r["fases"].replace(";", ", ").replace("—", "--"), l
        c[5] = r["nivel_obs"].replace(";", ", ").replace("-", "--").replace("nd", "n.d.") or "--"
        marca = r"$^\ddagger$" if r["desempate"] else ""
        if r["veredito"] == "divida":
            marca = r"$^\S$" if "inferência" in r["condicao_divida"] else ""
        c[7] = CL[r["veredito"]] + marca
        l = " & ".join(c)
        vistos += 1
    out.append(l)
assert vistos == 165
t = "\n".join(out)
t = troca(t, "Nível: observado, na ordem das fases; n.d.: não descrito.",
          r"Nível: observado, na ordem das fases; um valor único vale para todas as fases da obra; n.d.: não descrito. "
          r"Dívida: todas satisfazem a condição (i); $^\S$: por inferência, com nível não informado. "
          r"$^\ddagger$: indeterminada pelo critério de desempate (fase de incerteza só com verificação de tipo risco, sem dispensa declarada do juízo humano).")
t = troca(t, r"\texttt{anexo\_corpus\_165\_v01.csv}, no repositório", r"\texttt{dados/corpus/corpus.csv}, no repositório")
(V4 / "tab_anexo_corpus.tex").write_text(CAB + t, encoding="utf-8")
print("marcas do desempate:", t.count(r"indeterminado$^\ddagger$"))

# anexo em CSV, para o repositório de dados
E1 = Path("outputs/estrutura_artigo_v01")
VER = {"conforme": "conforme", "divida": "dívida de coordenação", "indeterminado": "indeterminado", "nao_aplicavel": "não aplicável"}
MAPA = set(ler(I / "mapa_2x2_v10.csv")["obra_ordem"])
linhas = []
for x in ler(E1 / "anexo_corpus_165_v01.csv").iter_rows(named=True):
    o = x["id"].lstrip("O")
    r = S[o]
    linhas.append(x | {"nivel_observado": r["nivel_obs"], "classificacao": VER[r["veredito"]], "analise": r["justificativa"],
                       "no_mapa_2x2": "sim" if o in MAPA else "não", "desempate": "sim" if r["desempate"] else "não",
                       "condicao_divida": r["condicao_divida"]})
assert len(linhas) == 165
pl.DataFrame(linhas).write_csv(I / "anexo_corpus_165_v02.csv")
shutil.copyfile(E1 / "refs_corpus_anexo.bib", I / "refs_corpus_anexo.bib")
(I / "figuras").mkdir(exist_ok=True)
for n in ("bibliometria", "cenarios_2035", "delphi", "futures_wheel", "prisma"):
    shutil.copyfile(f"outputs/insumos_artigo_v08/figuras/fig_{n}.png", I / f"figuras/fig_{n}.png")

# 7. Fig. 3 (mapa 2x2) com os IDs do anexo
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral"], "font.size": 7.5, "pdf.fonttype": 42})
ROT = {m[1]: m[2] for m in re.finditer(r"(?m)^([OE]\d+)\*? & (.*?) & ", t)}


def uni(x):
    ac = {"'": "\u0301", "`": "\u0300", '"': "\u0308", "~": "\u0303", "^": "\u0302"}
    x = re.sub(r"\\(['`\"~^])\{?(\w)\}?", lambda m: unicodedata.normalize("NFC", m[2] + ac[m[1]]), x)
    return re.sub(r"[{}]", "", x)


M = ler(I / "mapa_2x2_v10.csv")
ps, nl = 5.8, {"rob": 7, "fra": 11}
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
