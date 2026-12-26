#!/usr/bin/env python3
"""Etapa SEPARADA, só depois de gerados os dois CSVs do Claude: concordância com João, GPT-6.2 Sol e classificador @3.
Não decide nada: lista divergências para o João adjudicar. Uso: python3 comparar_parecer_claude_v01.py [versão, padrão 01]
B exclui os selados. Ressalva: a planilha de B que o João preencheu já mostrava uma sugestão de relevância feita por Claude."""
import csv, json, sys
from pathlib import Path
E = Path(__file__).resolve().parent / "execucoes"; V = sys.argv[1] if len(sys.argv) > 1 else "01"
A, B, S = E / "auditoria_excludes_v01", E / "revisao_encaminhados_v01", E / "revisao_claude_api_v01"
D, O, CAT = "DECISAO_JOAO_(incluir/excluir/duvida)", "OBSERVACAO_JOAO", ("incluir", "excluir", "duvida")
rd = lambda p, k: {r[k]: r for r in csv.DictReader(open(p, encoding="utf-8-sig", newline=""))}
nd = lambda v: v.strip().lower().replace("ú", "u")


def metricas(x, y):
    """Concordância bruta, kappa de Cohen e AC1 de Gwet, com 3 categorias. kappa None quando um lado é constante."""
    n = len(x); po = sum(a == b for a, b in zip(x, y)) / n
    px, py = [[v.count(c) / n for c in CAT] for v in (x, y)]
    pe = sum(a * b for a, b in zip(px, py)); pi = [(a + b) / 2 for a, b in zip(px, py)]; pg = sum(q * (1 - q) for q in pi) / (len(CAT) - 1)
    k = None if max(px) == 1 or max(py) == 1 else (po - pe) / (1 - pe)
    return {"n": n, "iguais": round(po * n), "bruta": round(po, 4), "kappa": None if k is None else round(k, 4), "AC1": round((po - pg) / (1 - pg), 4)}


def main():
    fa, fb = A / f"auditoria_60_parecer_ia_claude_v{V}.csv", B / f"revisao_encaminhados_v02_ia_claude_v{V}.csv"
    if not (fa.exists() and fb.exists()): sys.exit("pare: faltam os CSVs do Claude; rode revisao_cega_claude_v01.py antes")
    csv.field_size_limit(10_000_000); S.mkdir(exist_ok=True); tudo = {}
    ca, cb = rd(fa, "id"), rd(fb, "ordem"); m3 = {"include": "incluir", "exclude": "excluir", "manual_review": "duvida"}
    conj = {"A": (ca, rd(A / "auditoria_60_parecer_joao_v01.csv", "id"), rd(A / "auditoria_60_parecer_ia_gpt_v01.csv", "id"), {i: "excluir" for i in ca}),
            "B": (cb, rd(B / "revisao_encaminhados_v02_joao.csv", "ordem"), rd(B / "revisao_encaminhados_v02_joao_1.csv", "ordem"), {i: m3[r["decisao_triagem_@3"].strip()] for i, r in cb.items()})}
    for c, (cl, jo, gp, cls) in conj.items():
        ids = [i for i in cl if cl[i][D]]
        vs = {"claude": [nd(cl[i][D]) for i in ids], "joao": [nd(jo[i][D]) for i in ids], "gpt": [nd(gp[i][D]) for i in ids], "classificador": [cls[i] for i in ids]}
        for n, v in vs.items(): assert set(v) <= set(CAT), (c, n, set(v))
        tudo[c] = {f"{a} x {b}": metricas(vs[a], vs[b]) for a, b in (("claude", "joao"), ("claude", "gpt"), ("claude", "classificador"), ("joao", "gpt"))}
        div = [{"id": i, "titulo": cl[i]["titulo"], **{n: v[k] for n, v in vs.items()}, "obs_claude": cl[i][O], "obs_joao": jo[i][O], "obs_gpt": gp[i][O]}
               for k, i in enumerate(ids) if len({vs["claude"][k], vs["joao"][k], vs["gpt"][k]}) > 1]
        tudo[c]["divergencias"] = len(div)
        if div:
            with open(S / f"divergencias_{c}_v{V}.csv", "x", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, list(div[0]), lineterminator="\n"); w.writeheader(); w.writerows(div)
    with open(S / f"concordancia_v{V}.json", "x", encoding="utf-8") as f: json.dump(tudo, f, ensure_ascii=False, indent=1)
    print(json.dumps(tudo, ensure_ascii=False, indent=1))


if __name__ == "__main__": main()
