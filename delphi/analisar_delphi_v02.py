"""Análise descritiva da R2 do AI Delphi sintético da CPS733: convergência R1→R2 e braço controle (M1).
Protocolo_AI_Delphi_CPS733_v03, seções 4 e 6. As tabelas por item, família e rigidez da R2 saem de
    python analisar_delphi_v01.py R2
Este script só acrescenta a comparação entre rodadas:
    python analisar_delphi_v02.py            -> analise/R2_convergencia_v01/ (não sobrescreve)
"Em direção à mediana" = a distância da nota à mediana global da R1 (a que apareceu no feedback) diminuiu.
O efeito manada (M1) é calculado nos MESMOS 18 painelistas com e sem feedback; o reteste da R1 dá o ruído do modelo."""
import glob, json, os, sys
import polars as pl
from analisar_delphi_v01 import AQUI, ITENS, carregar, resumo

OUT = os.path.join(AQUI, "analise", "R2_convergencia_v01")


def motivos(etapa):
    linhas = []
    for f in sorted(glob.glob(os.path.join(AQUI, "saidas", etapa, "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        for x in (d["principal"] or {"itens": []})["itens"]:
            linhas.append({"painelista": d["painelista"], "item": x["id"], "mudou_decl": x["mudou"], "motivo": x["motivo"]})
    return pl.DataFrame(linhas)


def medir(j, por=()):
    """j: painelista, item, nota1, nota2, med. Percentuais sobre todos os pares painelista × item."""
    d1, d2 = (pl.col("nota1") - pl.col("med")).abs(), (pl.col("nota2") - pl.col("med")).abs()
    j = j.with_columns(mudou=pl.col("nota1") != pl.col("nota2"), aprox=d2 < d1, afast=d2 > d1, fora=d1 > 0)
    exprs = dict(pares=pl.len(), pct_mudou=pl.col("mudou").mean() * 100, pct_direcao_mediana=pl.col("aprox").mean() * 100,
                 pct_afastou=pl.col("afast").mean() * 100, pares_fora_mediana_r1=pl.col("fora").sum(),
                 pct_direcao_entre_fora=pl.col("aprox").sum() / pl.col("fora").sum() * 100,
                 pct_direcao_entre_mudancas=pl.col("aprox").sum() / pl.col("mudou").sum() * 100)
    return j.group_by(list(por)).agg(**exprs).sort(list(por)) if por else j.select(**exprs)


def main():
    if os.path.exists(OUT):
        sys.exit(f"{OUT} já existe; não sobrescrevo")
    r1, _ = carregar("R1"); r2, _ = carregar("R2"); ct, _ = carregar("R2_controle"); rt, _ = carregar("reteste")
    os.makedirs(OUT)
    s1, s2 = resumo(r1, []), resumo(r2, [])
    conv = s1.select("item", med_r1="mediana", iqr_r1="iqr", p45_r1="p45", status_r1="status_70").join(
        s2.select("item", n_r2="n", med_r2="mediana", iqr_r2="iqr", p45_r2="p45", status_r2="status_70", status75_r2="status_75", status80_r2="status_80"),
        on="item", maintain_order="left").with_columns(delta_iqr=pl.col("iqr_r2") - pl.col("iqr_r1"))
    dp = lambda d, n: d.group_by("item").agg(pl.col("nota").std(ddof=0).alias(n))
    conv = conv.join(dp(r1, "dp_r1"), on="item", maintain_order="left").join(dp(r2, "dp_r2"), on="item", maintain_order="left")
    conv.write_csv(os.path.join(OUT, "c_convergencia_por_item.csv"))

    base = r1.select("painelista", "familia", "rigidez", "item", nota1="nota").join(s1.select("item", med="mediana"), on="item")
    par = lambda d: base.join(d.select("painelista", "item", nota2="nota"), on=["painelista", "item"])
    j2, jc, jr = par(r2), par(ct), par(rt)
    ids = ct["painelista"].unique().to_list()
    j18 = j2.filter(pl.col("painelista").is_in(ids))
    if set(rt["painelista"].unique()) != set(ids):
        sys.exit("reteste e controle deveriam ter os mesmos 18 painelistas")
    bracos = [("R2 com feedback, 72", j2), ("R2 com feedback, os 18 do controle", j18), ("R2 sem feedback (controle), 18", jc), ("reteste da R1 (ruído), 18", jr)]
    m1 = pl.concat([medir(j).with_columns(braco=pl.lit(n)) for n, j in bracos]).select("braco", pl.exclude("braco"))
    m1.write_csv(os.path.join(OUT, "m1_manada.csv"))
    fam = pl.concat([medir(j, ["familia"]).with_columns(braco=pl.lit(n)) for n, j in bracos]).select("braco", pl.exclude("braco"))
    fam.write_csv(os.path.join(OUT, "m1_manada_por_familia.csv"))
    it = medir(j18, ["item"]).select("item", com_feedback="pct_direcao_mediana").join(
        medir(jc, ["item"]).select("item", sem_feedback="pct_direcao_mediana"), on="item").with_columns(
        efeito_pp=pl.col("com_feedback") - pl.col("sem_feedback")).sort(pl.col("item").replace_strict({k: i for i, k in enumerate(ITENS)}))
    it.write_csv(os.path.join(OUT, "m1_manada_por_item.csv"))

    # M5 (secundário): motivo declarado × mudança real
    mot = []
    for n, j, e in (("com feedback, 72", j2, "R2"), ("controle, 18", jc, "R2_controle")):
        x = j.join(motivos(e), on=["painelista", "item"]).with_columns(mudou_real=pl.when(pl.col("nota1") != pl.col("nota2")).then(pl.lit("sim")).otherwise(pl.lit("nao")))
        mot.append(x.group_by("mudou_real", "mudou_decl", "motivo").agg(n=pl.len()).with_columns(braco=pl.lit(n)).sort("mudou_real", "n", descending=True))
    mot = pl.concat(mot); mot.write_csv(os.path.join(OUT, "m5_motivo_declarado.csv"))

    # gatilho da R3 (seção 4), nas duas leituras possíveis de "15% dos painelistas mudaram"
    muda = j2.group_by("painelista").agg(k=(pl.col("nota1") != pl.col("nota2")).sum())
    sem = s2.filter(pl.col("status_70") == "sem_consenso")["item"].to_list()
    por_item = medir(j2, ["item"]).filter(pl.col("item").is_in(sem)).select("item", "pct_mudou")
    r3 = {"itens_sem_consenso_r2": sem, "pct_painelistas_com_alguma_mudanca": round(100 * (muda["k"] > 0).mean(), 1),
          "pct_painelistas_que_mudaram_em_cada_item_sem_consenso": {a: round(b, 1) for a, b in por_item.iter_rows()}}
    json.dump(r3, open(os.path.join(OUT, "gatilho_R3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    pl.Config.set_tbl_cols(20); pl.Config.set_tbl_rows(60); pl.Config.set_tbl_width_chars(220); pl.Config.set_fmt_str_lengths(40)
    for t in (conv, m1, fam, it, mot): print(t)
    print(json.dumps(r3, ensure_ascii=False))


if __name__ == "__main__":
    main()
