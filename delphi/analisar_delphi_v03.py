"""Compara duas rodadas seguidas com feedback do AI Delphi (uso previsto: R2 R3). As tabelas por item saem de analisar_delphi_v01.py R3.
    python analisar_delphi_v03.py R2 R3 [--so-imprimir]   -> analise/R3_convergencia_v01/ (não sobrescreve)
A mediana de referência é a da rodada anterior, a que apareceu no feedback. A R3 não tem braço controle:
a mudança R2→R3 não separa efeito do feedback e ruído do modelo."""
import os, sys
import polars as pl
from analisar_delphi_v01 import AQUI, carregar, resumo
from analisar_delphi_v02 import medir

a, b = sys.argv[1:3]
da, db = carregar(a)[0], carregar(b)[0]
sa, sb = resumo(da, []), resumo(db, [])
col = lambda s, n: s.select("item", **{f"n_{n}": "n", f"med_{n}": "mediana", f"iqr_{n}": "iqr", f"p45_{n}": "p45", f"status70_{n}": "status_70", f"status75_{n}": "status_75", f"status80_{n}": "status_80"})
j = da.select("painelista", "familia", "rigidez", "item", nota1="nota").join(db.select("painelista", "item", nota2="nota"), on=["painelista", "item"]).join(
    sa.select("item", med="mediana"), on="item")
item = col(sa, a).join(col(sb, b), on="item", maintain_order="left").join(medir(j, ["item"]).select("item", "pct_mudou", "pct_direcao_mediana"), on="item", maintain_order="left")
tab = {"c_convergencia_por_item": item, "mudancas_global": medir(j), "mudancas_por_familia": medir(j, ["familia"]), "mudancas_por_rigidez": medir(j, ["rigidez"])}
if "--so-imprimir" not in sys.argv:
    out = os.path.join(AQUI, "analise", f"{b}_convergencia_v01")
    os.makedirs(out)   # falha se já existir: não sobrescreve
    for n, t in tab.items():
        t.write_csv(os.path.join(out, n + ".csv"))
pl.Config.set_tbl_cols(20); pl.Config.set_tbl_rows(40); pl.Config.set_tbl_width_chars(240)
for t in tab.values(): print(t)
