"""CPS733 — concordância João × cps733_delegacao@3 na validação cega (n=60). Regras fixadas ANTES de abrir os resultados.

  python kappa_validacao_v01.py --joao <csv cego preenchido> --perfil <jsonl selado> [--out relatorio.md]

Regras pré-definidas (ver validacao_cega_v01_protocolo_v01.md):
 * manual_review é uma TERCEIRA categoria, nunca recodificada em include/exclude.
 * Principal: κ de Cohen não ponderado, 3 categorias (include/exclude/manual_review), IC 95% por bootstrap (semente fixa).
 * Complementar: κ 2 categorias só nos pares em que AMBOS decidiram include/exclude (n declarado, pares descartados listados).
 * Relato: tabela 3×3, concordância bruta, encaminhamentos a manual_review de cada lado.
 * Limiar do protocolo: κ ≥ 0,61 aplicado ao κ principal; o complementar é reportado, sem poder aprovar sozinho.
Polars; sem rede; sem banco."""
import argparse, csv, json, random, re
import polars as pl
CATS = ["include", "exclude", "manual_review"]
SEED = 20261207; B = 5000

def kappa(a, b, cats):
    n = len(a)
    if n == 0: return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)

def boot(a, b, cats):
    rng = random.Random(SEED); n = len(a); vals = []
    for _ in range(B):
        idx = [rng.randrange(n) for _ in range(n)]
        k = kappa([a[i] for i in idx], [b[i] for i in idx], cats)
        if k == k: vals.append(k)
    vals.sort()
    return (vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]) if vals else (float("nan"), float("nan"))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--joao", required=True); ap.add_argument("--perfil", required=True); ap.add_argument("--out")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.joao, encoding="utf-8-sig"), delimiter=";" if open(a.joao, encoding="utf-8-sig").read(4000).count(";") > open(a.joao, encoding="utf-8-sig").read(4000).count(",") else ","))
    col = next(c for c in rows[0] if c.startswith("julgamento_joao"))
    j = {(r["doi"].strip().lower() or "T:" + re.sub(r"\W+", "", r["titulo"].lower())): r[col].strip().lower() for r in rows}
    prof = {}
    for l in open(a.perfil):
        if l.strip():
            d = json.loads(l)
            if d.get("status") == "ok": prof[d["record_key"]] = d["decision"]
    pares = []
    for k, dec in prof.items():
        jj = j.get(k) or j.get(k.lower())
        if jj in CATS: pares.append((k, jj, dec))
    faltam = [k for k in prof if not (j.get(k) or j.get(k.lower()))]
    x = [p[1] for p in pares]; y = [p[2] for p in pares]; n = len(pares)
    k3 = kappa(x, y, CATS); lo, hi = boot(x, y, CATS)
    dec = [(p) for p in pares if p[1] != "manual_review" and p[2] != "manual_review"]
    k2 = kappa([p[1] for p in dec], [p[2] for p in dec], ["include", "exclude"]); lo2, hi2 = boot([p[1] for p in dec], [p[2] for p in dec], ["include", "exclude"]) if dec else (float("nan"),) * 2
    tab = pl.DataFrame({"joao": [p[1] for p in pares], "perfil3": [p[2] for p in pares]}).group_by(["joao", "perfil3"]).len()
    L = [f"# Validação cega @3 — relatório (n pareado = {n}; chamadas ok = {len(prof)}; sem julgamento do João = {len(faltam)})", "",
         f"**κ principal (3 categorias, não ponderado): {k3:.3f} (IC 95% bootstrap {lo:.3f}–{hi:.3f}; {B} reamostragens, semente {SEED})** — limiar do protocolo ≥ 0,61: {'ATINGIDO' if k3 >= 0.61 else 'NÃO atingido'}.",
         f"Concordância bruta: {sum(p[1]==p[2] for p in pares)}/{n}.", "",
         "## Tabela 3×3 (linhas = João; colunas = @3)", "| João \\ @3 | include | exclude | manual_review |", "|---|---|---|---|"]
    for c in CATS: L.append(f"| {c} | " + " | ".join(str(sum(1 for p in pares if p[1] == c and p[2] == d)) for d in CATS) + " |")
    L += ["", "## Encaminhamentos", f"- @3 → manual_review: {sum(1 for p in pares if p[2]=='manual_review')}; João → manual_review: {sum(1 for p in pares if p[1]=='manual_review')}.",
          f"- Ambos manual_review: {sum(1 for p in pares if p[1]==p[2]=='manual_review')}.",
          "", "## Complementar (2 categorias; só pares em que ambos decidiram)",
          f"- n = {len(dec)}; descartados do complementar = {n - len(dec)} (não recodificados). κ = {k2:.3f} (IC 95% {lo2:.3f}–{hi2:.3f}). Não aprova sozinho.", "",
          "Divergências include↔exclude NÃO são falsos positivos/negativos confirmados: são desacordos a examinar. Include na triagem = encaminhamento ao texto completo."]
    txt = "\n".join(L); print(txt)
    if a.out: open(a.out, "w", encoding="utf-8").write(txt + "\n")

if __name__ == "__main__": main()
