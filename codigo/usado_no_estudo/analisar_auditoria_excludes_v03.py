#!/usr/bin/env python3
"""Análise da auditoria cega PARCIAL (60 primeiros itens; decisão do João, 26/12/2026). Cálculo da v02 (escrito antes do preenchimento) sem mudança;
v03 só lê o arquivo do João e acrescenta a comparação com o GPT-6.2 Sol (High) e a lista de divergências.
Por estrato: taxa de falso exclude com IC 95% de Wilson. Geral: média das taxas ponderada pelo tamanho de cada estrato (peso × itens na lista de 241).
'duvida' fica à parte: cenário 1 conta só 'incluir'; cenário 2 conta 'incluir' + 'duvida'. Faixa geral = soma dos limites de Wilson por estrato (conservadora).
Uso: python3 analisar_auditoria_excludes_v03.py <dir_auditoria>   (só depois das 60 decisões; é este script que abre a CHAVE)"""
import csv, json, math, sys
from pathlib import Path
d = Path(sys.argv[1]); COL = "DECISAO_JOAO_(incluir/excluir/duvida)"
R = {r["id"]: r[COL].strip().lower().replace("ú", "u") for r in csv.DictReader(open(d/"auditoria_60_parecer_joao_v01.csv", encoding="utf-8-sig"))}
falta = [i for i, v in R.items() if v not in ("incluir", "excluir", "duvida")]
if len(R) != 60 or falta: sys.exit(f"pare: {len(R)} linhas; sem decisão válida: {falta}")
K = json.loads((d/"auditoria_excludes_CHAVE_v01.json").read_text())["itens"]
def wilson(k, n, z=1.96):
    p = k/n; den = 1+z*z/n; c = (p+z*z/(2*n))/den; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0, c-h), min(1, c+h)
N = {e: sum(x["peso"] for x in K if x["estrato"] == e) for e in "ABC"}; T = sum(N.values())
for nome, conta in (("só 'incluir'", {"incluir"}), ("'incluir' + 'duvida'", {"incluir", "duvida"})):
    tot = lo_t = hi_t = 0
    for e in "ABC":
        ids = [x["id"] for x in K if x["estrato"] == e and x["id"] in R]; n = len(ids)
        if not n: sys.exit(f"pare: estrato {e} sem itens entre os 60")
        k = sum(R[i] in conta for i in ids); lo, hi = wilson(k, n); tot += N[e]*k/n; lo_t += N[e]*lo; hi_t += N[e]*hi
        print(f"[{nome}] estrato {e}: {k}/{n} = {k/n:.1%} (IC 95% {lo:.1%}–{hi:.1%}); representa {N[e]:.0f} excludes")
    print(f"[{nome}] geral ponderado: {tot/T:.1%} (faixa conservadora {lo_t/T:.1%}–{hi_t/T:.1%}), cerca de {tot:.0f} de {T:.0f}\n")

C = ("incluir", "excluir", "duvida"); rd = lambda p: {r["id"]: r for r in csv.DictReader(open(d/p, encoding="utf-8-sig"))}
J, G = rd("auditoria_60_parecer_joao_v01.csv"), rd("auditoria_60_parecer_ia_gpt_v01.csv"); g = {i: G[i][COL].strip().lower().replace("ú", "u") for i in R}
print("João (linhas) × GPT (colunas)", C)
for a in C: print(f"  {a}", [sum(R[i] == a and g[i] == b for i in R) for b in C])
po = sum(R[i] == g[i] for i in R)/60; pe = sum(sum(v == c for v in R.values())*sum(v == c for v in g.values()) for c in C)/3600
print(f"concordância João × GPT: {po*60:.0f}/60 = {po:.1%}; kappa (3 categorias) = {(po-pe)/(1-pe):.3f}")
print(f"concordância João × @3 (todos exclude): {sum(v == 'excluir' for v in R.values())}/60; kappa não informativo, porque o @3 é constante na lista\n")
E = {x["id"]: x for x in K}; out = [{"id": i, "estrato": E[i]["estrato"], "record_key": E[i]["record_key"], "decisao_@1": E[i]["decisao_@1"], "decisao_@3": "exclude", "confianca_@3": E[i]["confianca_@3"], "titulo": J[i]["titulo"], "ano": J[i]["ano"], "doi": J[i]["doi"],
        "joao": R[i], "observacao_joao": J[i]["OBSERVACAO_JOAO"], "gpt": g[i], "observacao_gpt": G[i]["OBSERVACAO_JOAO"]} for i in R if R[i] != "excluir" or R[i] != g[i]]
p = d/"auditoria_60_divergencias_v01.csv"
with open(p, "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n"); w.writeheader(); w.writerows(out)
for x in out: print(json.dumps(x, ensure_ascii=False, indent=1))
