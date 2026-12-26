#!/usr/bin/env python3
"""Sensibilidade post hoc da auditoria dos excluídos: taxa ponderada se AUD001, AUD008, AUD020 e os outros dois
itens de domínio vizinho contassem como inclusão (6 falsos excludes no estrato A, em vez de 1).
Estratos e itens vêm da chave da auditoria. Uso (na raiz da disciplina): python3 levantamento/sensibilidade_auditoria_v01.py"""
import csv, json
from collections import Counter
from pathlib import Path
D = Path("levantamento/execucoes/auditoria_excludes_v01")
ch = json.loads((D/"auditoria_excludes_CHAVE_v01.json").read_text(encoding="utf-8"))
est = {i["id"]: i["estrato"] for i in ch["itens"]}
ids = [next(v for v in r.values() if str(v).startswith("AUD")) for r in csv.DictReader(open(D/"auditoria_60_parecer_joao_v01.csv", encoding="utf-8-sig"))]
n = Counter(est[i] for i in ids); N = {"A": ch["estratos"]["A"], "B": ch["estratos"]["B"], "C": ch["quadro_C"]}
taxa = lambda fA: 100 * (fA / n["A"] * N["A"]) / sum(N.values())
print("auditados por estrato:", dict(n), "| quadro:", N, sum(N.values()))
print(f"observado (1 no estrato A): {taxa(1):.2f}% | com os cinco (6 no estrato A): {taxa(6):.2f}%")
