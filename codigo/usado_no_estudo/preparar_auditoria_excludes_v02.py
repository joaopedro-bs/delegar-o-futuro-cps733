#!/usr/bin/env python3
"""Auditoria cega dos excludes do cps733_delegacao@3 (insumo 8; desenho aprovado pelo João em 09/12/2026: 'o mais correto').
Estratos pela decisão do @1: A = @1 include (130, censo); B = @1 manual_review (51, censo);
C = @1 exclude (1.221; amostra aleatória simples de 60, semente fixa, sem os itens já julgados na validação dos 60).
Saídas: planilha CEGA embaralhada (sem decisão de perfil nem estrato) + chave lacrada (sha256) para a análise.
Só biblioteca padrão. Uso: python3 preparar_auditoria_excludes_v01.py <auditoria_excludes_base_v01.csv> <dir_saida>"""
import csv, hashlib, json, random, sys
csv.field_size_limit(10_000_000)  # v02: o v01 parava em resumo com mais de 131.072 caracteres; desenho e semente iguais
from pathlib import Path
SEED, N_C = 20261209, 60
src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
rows = list(csv.DictReader(open(src, encoding="utf-8-sig")))
est = {"include": "A", "manual_review": "B", "exclude": "C"}
S = {"A": [], "B": [], "C": []}
for r in rows:
    if r["decisao_@3"] != "exclude": continue
    S[est[r["decisao_@1_historico"]]].append(r)
print("estratos:", {k: len(v) for k, v in S.items()})
assert (len(S["A"]), len(S["B"]), len(S["C"])) == (130, 51, 1221), "contagens diferentes do esperado (130/51/1221): pare e mande ao Claude"
quadro_C = sorted([r for r in S["C"] if r["em_validacao_60"] != "sim"], key=lambda r: r["record_key"])
rnd = random.Random(SEED)
amostra_C = rnd.sample(quadro_C, N_C)
itens = [("A", r) for r in S["A"]] + [("B", r) for r in S["B"]] + [("C", r) for r in amostra_C]
rnd.shuffle(itens)
cega, chave = [], []
for i, (e, r) in enumerate(itens, 1):
    idc = f"AUD{i:03d}"
    cega.append({"id": idc, "titulo": r["titulo"], "ano": r["ano"], "venue": r["venue"], "tipo_publicacao": r["tipo_publicacao"],
                 "idioma": r["idioma"], "doi": r["doi"], "url_pagina": r["url_pagina"], "resumo": r["resumo"],
                 "DECISAO_JOAO_(incluir/excluir/duvida)": "", "OBSERVACAO_JOAO": ""})
    peso = {"A": 1.0, "B": 1.0, "C": len(quadro_C) / N_C}[e]
    chave.append({"id": idc, "record_key": r["record_key"], "estrato": e, "peso": peso, "decisao_@1": r["decisao_@1_historico"],
                  "confianca_@3": r["confianca_@3"], "resumo_confere_com_triagem": r["resumo_confere_com_triagem"]})
with open(out / "auditoria_excludes_CEGA_v01.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(cega[0])); w.writeheader(); w.writerows(cega)
kp = out / "auditoria_excludes_CHAVE_v01.json"
kp.write_text(json.dumps({"semente": SEED, "n_C": N_C, "quadro_C": len(quadro_C), "estratos": {k: len(v) for k, v in S.items()}, "itens": chave}, ensure_ascii=False, indent=1))
(out / "auditoria_excludes_CHAVE_v01.json.sha256").write_text(hashlib.sha256(kp.read_bytes()).hexdigest() + "  " + kp.name + "\n")
print(f"planilha cega: {len(cega)} itens (A 130 + B 51 + C {N_C}); quadro de C sem os da validação: {len(quadro_C)}")
print("NÃO abra o arquivo CHAVE antes de terminar a planilha cega.")
