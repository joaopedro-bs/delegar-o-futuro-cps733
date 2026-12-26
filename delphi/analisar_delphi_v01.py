"""Análise descritiva do AI Delphi sintético da CPS733 (rodadas do tipo R1).
Protocolo: Protocolo_AI_Delphi_CPS733_v03, seção 6 (M3: unidade = célula; sem inferência sobre as 72).
Uso:  python analisar_delphi_v01.py <etapa> [--base base] [--reteste reteste]
      ex.: python analisar_delphi_v01.py R1 --base base --reteste reteste
Lê saidas/<etapa>/*.json gravados por rodar_delphi_v02.py; grava em analise/<etapa>_v01/ sem sobrescrever.
A parte da R2 (convergência e braço controle, M1) entra em analisar_delphi_v02.py."""
import argparse, glob, json, os, sys
import polars as pl

AQUI = os.path.dirname(os.path.abspath(__file__))
MATRIZ = os.path.join(AQUI, "..", "dados", "matriz", "matriz_delegacao_v02_usada_no_delphi.csv")
LIMIARES = (0.70, 0.75, 0.80)   # 70% primário; 75% e 80% = sensibilidade (M4)
ITENS = [f"F{k}" for k in range(1, 10)] + ["C1", "C2", "C3", "C4"]


def carregar(etapa):
    linhas, cegos = [], []
    for f in sorted(glob.glob(os.path.join(AQUI, "saidas", etapa, "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        base = {"painelista": d["painelista"], "persona": d["persona"], "familia": d["familia"], "rigidez": d["rigidez"] or "base"}
        if d.get("principal"):
            for x in d["principal"]["itens"]:
                linhas.append({**base, "item": x["id"], "nota": int(x["nota"]), "justificativa": x["justificativa"]})
        if d.get("cego"):
            for x in d["cego"]["niveis"]:
                cegos.append({**base, "item": x["id"], "nivel_cego": int(x["nivel"])})
    if not linhas:
        sys.exit(f"nenhuma saída válida em saidas/{etapa}")
    return pl.DataFrame(linhas), pl.DataFrame(cegos)


def resumo(df, por):
    g = df.group_by(por + ["item"]).agg(
        n=pl.len(),
        mediana=pl.col("nota").median(),
        q1=pl.col("nota").quantile(0.25, interpolation="linear"),
        q3=pl.col("nota").quantile(0.75, interpolation="linear"),
        p45=(pl.col("nota") >= 4).mean(),
        p12=(pl.col("nota") <= 2).mean(),
    ).with_columns(iqr=pl.col("q3") - pl.col("q1"))
    for lim in LIMIARES:
        tag = int(lim * 100)
        g = g.with_columns(
            pl.when((pl.col("p45") >= lim) & (pl.col("iqr") <= 1)).then(pl.lit("consenso_concorda"))
            .when((pl.col("p12") >= lim) & (pl.col("iqr") <= 1)).then(pl.lit("consenso_discorda"))
            .otherwise(pl.lit("sem_consenso")).alias(f"status_{tag}"))
    ordem = {it: i for i, it in enumerate(ITENS)}
    return g.with_columns(pl.col("item").replace_strict(ordem, return_dtype=pl.Int32).alias("_o")).sort(por + ["_o"]).drop("_o")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("etapa"); ap.add_argument("--base"); ap.add_argument("--reteste")
    a = ap.parse_args()
    out = os.path.join(AQUI, "analise", f"{a.etapa}_v01")
    if os.path.exists(out):
        sys.exit(f"{out} já existe; não sobrescrevo (crie v02)")
    os.makedirs(out)
    df, cego = carregar(a.etapa)
    df.write_csv(os.path.join(out, "respostas_longas.csv"))

    # (a) consenso global, (b) por família, (e) por rigidez
    resumo(df, []).write_csv(os.path.join(out, "a_consenso_global.csv"))
    resumo(df, ["familia"]).write_csv(os.path.join(out, "b_por_familia.csv"))
    resumo(df, ["rigidez"]).write_csv(os.path.join(out, "e_por_rigidez.csv"))
    resumo(df, ["familia", "rigidez"]).write_csv(os.path.join(out, "celulas_familia_rigidez.csv"))

    # M3: decomposição descritiva — quanto da variância da nota acompanha cada fator, item a item
    dec = []
    for it in ITENS:
        s = df.filter(pl.col("item") == it)
        vt = s["nota"].var(ddof=0) or 0.0
        row = {"item": it, "var_total": round(vt, 4)}
        for fat in ("familia", "persona", "rigidez"):
            m = s.group_by(fat).agg(pl.col("nota").mean().alias("m"), pl.len().alias("n"))
            mu = s["nota"].mean()
            vb = float(((m["m"] - mu) ** 2 * m["n"]).sum() / s.height)
            row[f"share_{fat}"] = round(vb / vt, 3) if vt else None
        dec.append(row)
    pl.DataFrame(dec).write_csv(os.path.join(out, "m3_decomposicao_variancia.csv"))

    # (f) E2: nível cego × nível da matriz
    mz = pl.read_csv(MATRIZ).select(pl.col("fase_id").alias("item"), pl.col("nivel_admissivel").cast(pl.Int64))
    if cego.height:
        c = cego.join(mz, on="item")
        c.group_by("item").agg(
            n=pl.len(), mediana_cego=pl.col("nivel_cego").median(), nivel_matriz=pl.col("nivel_admissivel").first(),
            igual=(pl.col("nivel_cego") == pl.col("nivel_admissivel")).mean(),
            acima=(pl.col("nivel_cego") > pl.col("nivel_admissivel")).mean(),
            abaixo=(pl.col("nivel_cego") < pl.col("nivel_admissivel")).mean(),
        ).sort("item").write_csv(os.path.join(out, "f_cego_vs_matriz.csv"))
        c.group_by("familia", "item").agg(mediana_cego=pl.col("nivel_cego").median(),
                                          igual=(pl.col("nivel_cego") == pl.col("nivel_admissivel")).mean()
                                          ).sort("familia", "item").write_csv(os.path.join(out, "f_cego_vs_matriz_por_familia.csv"))

    # (h) M2: painel × linha de base sem persona, por família
    if a.base:
        b, _ = carregar(a.base)
        pm = df.group_by("familia", "item").agg(media_painel=pl.col("nota").mean())
        bm = b.group_by("familia", "item").agg(media_base=pl.col("nota").mean(), n_base=pl.len())
        pm.join(bm, on=["familia", "item"]).with_columns(delta=pl.col("media_painel") - pl.col("media_base")) \
          .sort("familia", "item").write_csv(os.path.join(out, "h_painel_vs_base.csv"))

    # (d) estabilidade: reteste × R1 para os mesmos painelistas
    if a.reteste:
        r, _ = carregar(a.reteste)
        j = df.select("painelista", "familia", "item", "nota").join(
            r.select("painelista", "item", pl.col("nota").alias("nota_reteste")), on=["painelista", "item"])
        j.with_columns(dif=(pl.col("nota") - pl.col("nota_reteste")).abs()).group_by("familia").agg(
            pares=pl.len(), iguais=(pl.col("dif") == 0).mean(), ate_1=(pl.col("dif") <= 1).mean()
        ).sort("familia").write_csv(os.path.join(out, "d_reteste_por_familia.csv"))

    g = resumo(df, [])
    print(g.select("item", "n", "mediana", "iqr", "p45", "status_70", "status_75", "status_80"))
    print("saídas em", out)


if __name__ == "__main__":
    main()
