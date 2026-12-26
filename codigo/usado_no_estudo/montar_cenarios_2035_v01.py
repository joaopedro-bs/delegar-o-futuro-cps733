"""Insumo 5b: cenários 2035 (D14). Eixos: capacidade agêntica × maturidade da verificação e da proveniência.
Elaboração exploratória do pesquisador sobre a matriz aprovada (M1–M5) e a síntese v01; não é previsão nem painel.
Lógica: a CONDIÇÃO da fase (risco/incerteza) não muda com a capacidade; a maturidade da verificação só converte
subtarefas de incerteza em risco quando surge referência (ex.: parte de F3). A capacidade eleva a PRESSÃO por delegar.
Dívida no cenário = nível provável sob a pressão > nível admissível."""
import polars as pl, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
OUT=Path("../outputs/insumos_artigo_v01")
F=["F1","F2","F3","F4","F5","F6","F7","F8","F9"]
NOME={"F1":"Enquadramento","F2":"Varredura","F3":"Sinais fracos","F4":"Análise","F5":"Interpretação","F6":"Cenários","F7":"Priorização","F8":"Decisão","F9":"Comunicação"}
ADM_BAIXA={"F1":1,"F2":2,"F3":1,"F4":2,"F5":1,"F6":1,"F7":1,"F8":0,"F9":2}          # matriz aprovada
ADM_ALTA=dict(ADM_BAIXA, F3=2)  # referência retrospectiva madura converte só a parte recorrente de F3 em risco (o novo segue incerteza)
PROV_BAIXA={"F1":1,"F2":2,"F3":1,"F4":2,"F5":1,"F6":1,"F7":1,"F8":0,"F9":2}          # padrão dominante nos conformes (síntese v01)
PROV_ALTA={"F1":1,"F2":3,"F3":3,"F4":3,"F5":2,"F6":2,"F7":2,"F8":1,"F9":3}           # pressão de agentes contínuos
CEN=[("C1","Assistente vigiado","baixa","baixa",PROV_BAIXA,ADM_BAIXA),
     ("C2","Verificação à frente","baixa","alta",PROV_BAIXA,ADM_ALTA),
     ("C3","Delegação a descoberto","alta","baixa",PROV_ALTA,ADM_BAIXA),
     ("C4","Delegação calibrada","alta","alta",PROV_ALTA,ADM_ALTA)]
# nível 3 em fase de risco não é dívida quando a maturidade alta torna a subtarefa mecânica e conferível (M4)
def divida(cid,f,p,a):
    if p<=a: return False
    if cid=="C4" and f in ("F2","F4","F9") and p==3: return False
    return True
rows=[]
for cid,n,cap,mat,P,A in CEN:
    for f in F:
        rows.append(dict(cenario=cid,nome=n,capacidade_agentica=cap,maturidade_verificacao=mat,fase=f,fase_nome=NOME[f],
                         nivel_provavel=P[f],nivel_admissivel=A[f],divida=divida(cid,f,P[f],A[f])))
df=pl.DataFrame(rows); df.write_csv(OUT/"cenarios_2035_v01.csv")
res=df.group_by(["cenario","nome"]).agg(pl.col("divida").sum().alias("fases_com_divida"),pl.col("fase").filter(pl.col("divida")).str.join(",").alias("quais")).sort("cenario")
print(res.rows())
# figura (P&B: dívida = hachura)
fig,ax=plt.subplots(figsize=(12,8.4)); ax.set_xlim(0,2); ax.set_ylim(0,2.08); ax.axis("off")
pos={"C1":(0,0),"C2":(0,1),"C3":(1,0),"C4":(1,1)}
for cid,n,cap,mat,P,A in CEN:
    x0,y0=pos[cid]
    ax.add_patch(plt.Rectangle((x0,y0),1,1,fill=False,ec="black",lw=1.2))
    ax.text(x0+0.5,y0+0.9,f"{cid} — {n}",ha="center",fontsize=12,fontweight="bold")
    ax.text(x0+0.5,y0+0.83,f"capacidade {cap} · verificação {mat}",ha="center",fontsize=9,style="italic")
    w=0.92/9
    for i,f in enumerate(F):
        x=x0+0.04+i*w; d=divida(cid,f,P[f],A[f])
        ax.add_patch(plt.Rectangle((x,y0+0.3),w*0.92,0.36,fc="white",ec="black",hatch="////" if d else None,lw=0.8))
        ax.text(x+w*0.46,y0+0.56,str(P[f]),ha="center",fontsize=12,fontweight="bold",bbox=dict(fc="white",ec="none",pad=0.5))
        lab = "máx 3m" if (mat=="alta" and f in ("F2","F4","F9")) else f"máx {A[f]}"
        ax.text(x+w*0.46,y0+0.38,lab,ha="center",fontsize=6.5,bbox=dict(fc="white",ec="none",pad=0.3))
        ax.text(x+w*0.46,y0+0.24,f,ha="center",fontsize=8)
    nd=sum(divida(cid,f,P[f],A[f]) for f in F)
    ax.text(x0+0.5,y0+0.08,f"fases com dívida: {nd} de 9",ha="center",fontsize=10)
ax.annotate("",xy=(2,2.0),xytext=(0,2.0),arrowprops=dict(arrowstyle="->"))
ax.text(1,2.03,"capacidade agêntica →",ha="center",fontsize=10)
ax.text(-0.04,1,"maturidade da verificação e da proveniência →",rotation=90,va="center",ha="center",fontsize=10)
fig.text(0.02,0.01,"Número grande = nível provável de delegação (0–3) sob a pressão do cenário; 'máx' = teto admissível pela matriz; '3m' = nível 3 só em subtarefa mecânica e conferível (M4), ampliada pela verificação madura.\nHachura = dívida de coordenação.\n"
         "F1 Enquadramento · F2 Varredura · F3 Sinais fracos · F4 Análise · F5 Interpretação · F6 Cenários · F7 Priorização · F8 Decisão · F9 Comunicação.\n"
         "Cenários exploratórios (horizonte 2035), elaborados pelo pesquisador sobre a matriz e a síntese de casos; não são previsão nem resultado de painel.",fontsize=8)
fig.savefig(OUT/"fig_cenarios_2035_v01.pdf",bbox_inches="tight"); fig.savefig(OUT/"fig_cenarios_2035_v01.png",dpi=300,bbox_inches="tight"); plt.close(fig)
