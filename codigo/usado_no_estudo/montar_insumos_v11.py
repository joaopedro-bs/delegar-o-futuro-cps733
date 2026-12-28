#!/usr/bin/env python3
"""Insumos v11. Parte da v10 e não a sobrescreve. Duas mudanças, decididas pelo João em 28/12/2026:
1. Cenários: nível provável, teto e dívida passam a usar a mesma unidade, o juízo principal da fase. C4 tem 8 fases com
   dívida. Uma coluna à parte mostra a hipótese em que, em F2, F4 e F9, o nível 3 fica só em subtarefas mecânicas (5 fases).
   Níveis e tetos da matriz não mudam.
2. O54 (Tanhuanpää et al.): nível 1 em F7, e não 0. Docentes e chefias modificaram resultados vindos da IA (p. 20). Segue conforme.
Uso (na raiz da disciplina): python3 levantamento/montar_insumos_v11.py"""
import csv
import shutil
from collections import Counter
from pathlib import Path

csv.field_size_limit(10**7)
A, B = Path("outputs/insumos_artigo_v10"), Path("outputs/insumos_artigo_v11")
FORA = {"cenarios_2035_v01.csv", "sintese_casos_v11.csv", "anexo_corpus_165_v03.csv"}


def rd(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))


def wr(p, r):
    with open(p, "x", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(r[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(r)


B.mkdir()
for q in A.iterdir():
    if q.is_file() and q.name not in FORA and not q.name.startswith("numeros_artigo"):
        shutil.copy(q, B / q.name)

novo = []
for x in rd(A / "cenarios_2035_v01.csv"):
    madura = x["maturidade_verificacao"] == "alta" and x["fase"] in ("F2", "F4", "F9")
    p, t = int(x["nivel_provavel"]), int(x["nivel_admissivel"])
    # na hipótese, o juízo principal dessas fases fica no teto e só a subtarefa mecânica chega ao 3
    hip = p > t and not (madura and p == 3)
    novo.append({k: v for k, v in x.items() if k not in ("nivel_admissivel", "divida")} | {
        "teto": t, "divida": str(p > t).lower(), "nivel_3_em_subtarefa_mecanica": "admitido" if madura else "não",
        "divida_se_nivel_3_so_em_subtarefa": str(hip).lower()})
conta = lambda c: [Counter(x["cenario"] for x in novo if x[c] == "true")[f"C{i}"] for i in range(1, 5)]
assert conta("divida") == [0, 0, 8, 8] and conta("divida_se_nivel_3_so_em_subtarefa") == [0, 0, 8, 5]
wr(B / "cenarios_2035_v02.csv", novo)

s = rd(A / "sintese_casos_v11.csv")
x = next(x for x in s if x["ordem"] == "54")
assert (x["fases"], x["nivel_obs"], x["veredito"]) == ("F7;F8", "0", "conforme")
x["nivel_obs"] = "1;0"
x["justificativa"] = "texto completo: docentes e chefias examinam, modificam e rejeitam saídas do agente (nível 1 em F7); juízo e decisão finais são humanos (nível 0 em F8)"
x["nota_revisao"] += "; nível em F7 de 0 para 1 (João, 28/12/2026)"
wr(B / "sintese_casos_v12.csv", s)
print(conta("divida"), conta("divida_se_nivel_3_so_em_subtarefa"), Counter(x["veredito"] for x in s if x["grupo"] == "corpus"))
