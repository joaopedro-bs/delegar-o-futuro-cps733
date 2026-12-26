"""AI Delphi sintético da CPS733 — Rodada 2 (feedback global + braço controle sem feedback). Versão v01.
Protocolo: Protocolo_AI_Delphi_CPS733_v03, seções 4 e 5 (M1, M5, M6, P3, P4). Reusa rodar_delphi_v02.py sem alterá-lo.
Rodar de dentro de ~/slr-rag-agentic-pipeline com .venv e .env carregados:
    python .../rodar_delphi_r2_v01.py --seco     (monta feedback e exemplos de prompt; nenhuma chamada paga)
    python .../rodar_delphi_r2_v01.py            (R2 = 72 com feedback + controle = 18 sem feedback)
Nada é sobrescrito: painelista já salvo é pulado. Log e teto de US$ 20 são os mesmos da R1 (log_delphi_v02.csv).

Escolhas de implementação (o protocolo não detalha):
- R2 é uma conversa nova, sem a pergunta cega (que é só da R1); o painelista vê a própria nota da R1, não a justificativa.
- Prompts dos dois braços são iguais, salvo o bloco de feedback e os dois motivos que só existem com feedback.
- A ordem dos itens é a mesma nos dois braços para o mesmo painelista.
- O sorteio do controle usa a semente 733, a mesma do reteste: são os mesmos 18, o que permite descontar o ruído do modelo."""
import datetime, glob, json, os, random, sys
import polars as pl
import rodar_delphi_v02 as r1

SCRIPT = os.path.basename(__file__)
_logar = r1.logar
r1.logar = lambda row: _logar({**row, "script": SCRIPT})

FASES_ID = [f"F{k}" for k in range(1, 10)]
CEN_ID = ["C1", "C2", "C3", "C4"]
MOTIVOS = {"argumento_novo", "posicao_do_grupo", "reconsideracao_propria", "nao_mudou"}
ARQ_FEEDBACK = os.path.join(r1.AQUI, "prompts", "feedback_R2_v01.json")


def carregar_r1():
    d = {}
    for f in sorted(glob.glob(os.path.join(r1.AQUI, "saidas", "R1", "*.json"))):
        x = json.load(open(f, encoding="utf-8"))
        d[x["painelista"]] = {i["id"]: i for i in x["principal"]["itens"]}
    if len(d) != 72:
        raise SystemExit(f"R1 incompleta: {len(d)} de 72")
    return d


def montar_feedback(notas_r1):
    """Facilitador = só código: mediana, IQR, distribuição e 3 justificativas perto de P25, P50 e P75."""
    fb = {}
    for it in FASES_ID + CEN_ID:
        s = pl.Series([notas_r1[p][it]["nota"] for p in sorted(notas_r1)])
        q = {k: s.quantile(k / 100, interpolation="linear") for k in (25, 50, 75)}
        rnd, usados, just = random.Random(f"{r1.SEMENTE}|feedback|{it}"), set(), []
        for k in (25, 50, 75):
            livres = [p for p in sorted(notas_r1) if p not in usados]
            dmin = min(abs(notas_r1[p][it]["nota"] - q[k]) for p in livres)
            p = rnd.choice([p for p in livres if abs(notas_r1[p][it]["nota"] - q[k]) == dmin])
            usados.add(p)
            just.append({"percentil": k, "painelista": p, "nota": notas_r1[p][it]["nota"], "texto": notas_r1[p][it]["justificativa"]})
        fb[it] = {"n": len(s), "mediana": q[50], "q1": q[25], "q3": q[75], "iqr": q[75] - q[25],
                  "dist_pct": {str(v): round(100 * (s == v).sum() / len(s)) for v in range(1, 6)}, "justificativas": just}
    return fb


def prompt_r2(fases, ordem_a, ordem_b, minhas, fb):
    base = r1.prompt_principal(fases, ordem_a, ordem_b).split("\n\nTAREFA\n")[0]
    base = base.replace("Agora veja a proposta de um pesquisador.\n\n", "", 1)
    num = lambda v: f"{v:g}".replace(".", ",")
    ids = ordem_a + ordem_b
    abertura = ("\n\nSEGUNDA RODADA\nVocê já respondeu a este instrumento na primeira rodada. Abaixo, para cada item, está a nota que você deu"
                + (", o resumo das respostas do painel (72 respostas anônimas) e três justificativas anônimas de outros participantes.\n" if fb else ".\n"))
    linhas = []
    for i in ids:
        l = f"{i} — sua nota na rodada 1: {minhas[i]['nota']}."
        if fb:
            f = fb[i]
            l += (f"\n   Painel: mediana {num(f['mediana'])}; intervalo interquartil {num(f['iqr'])} ({num(f['q1'])} a {num(f['q3'])}); "
                  "distribuição: " + ", ".join(f"nota {v} = {f['dist_pct'][str(v)]}%" for v in range(1, 6)) + ".\n   Justificativas:\n"
                  + "\n".join(f"   - \"{j['texto'].strip()}\"" for j in f["justificativas"]))
        linhas.append(l)
    motivos = ('"argumento_novo" (um argumento novo no resumo do painel), "posicao_do_grupo" (a posição do grupo), ' if fb else "") + \
        '"reconsideracao_propria" (reconsideração própria) ou "nao_mudou"'
    tarefa = ("\n\nTAREFA\nResponda de novo a todos os itens. Você pode manter ou mudar cada nota.\n"
              "Bloco A: para cada fase, dê sua concordância com o nível máximo proposto (1 = discordo totalmente, 2 = discordo, 3 = neutro, 4 = concordo, 5 = concordo totalmente) e uma justificativa de até 60 palavras.\n"
              "Bloco B: para cada cenário, dê a plausibilidade de ele ocorrer até 2035 (1 = implausível … 5 = muito plausível) e uma justificativa de até 60 palavras.\n"
              f'Em todos os itens, informe também "mudou" ("sim" ou "nao", em relação à sua nota da rodada 1) e "motivo": {motivos}.\n\n'
              "FORMATO (só JSON válido, nada fora dele):\n"
              '{"itens": [{"id": "F1", "nota": 4, "justificativa": "...", "mudou": "sim ou nao", "motivo": "..."}]}\n'
              f"Inclua os 13 itens, nesta ordem: {', '.join(ids)}.")
    return r1.CONTEXTO + "\n\n" + base + abertura + "\n".join(linhas) + tarefa


def validador(com_feedback):
    permitidos = MOTIVOS if com_feedback else {"reconsideracao_propria", "nao_mudou"}
    return lambda d: r1.valido_principal(d) and len(d["itens"]) == 13 and all(
        x.get("mudou") in ("sim", "nao") and x.get("motivo") in permitidos for x in d["itens"])


def main():
    seco = "--seco" in sys.argv
    fases, notas = r1.carregar_fases(), carregar_r1()
    fb = montar_feedback(notas)
    if os.path.exists(ARQ_FEEDBACK):
        if json.load(open(ARQ_FEEDBACK, encoding="utf-8")) != fb:
            raise SystemExit("feedback recalculado difere do salvo; parar")
    else:
        json.dump(fb, open(ARQ_FEEDBACK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    controle = r1.painelistas("reteste")
    # controle logo depois do mesmo painelista com feedback, para os dois braços correrem juntos
    ids_controle = {c[0] for c in controle}
    fila = []
    for p in r1.painelistas("R1"):
        fila.append(("R2", p))
        if p[0] in ids_controle:
            fila.append(("R2_controle", p))
    assert len(fila) == 90
    dia, visto = None, {}
    for etapa, (pid_full, pid, fam, rig) in fila:
        rnd = random.Random(f"{r1.SEMENTE}|R2|{pid_full}")
        ordem_a, ordem_b = rnd.sample(FASES_ID, 9), rnd.sample(CEN_ID, 4)
        com_fb = etapa == "R2"
        prompt = prompt_r2(fases, ordem_a, ordem_b, notas[pid_full], fb if com_fb else None)
        if seco:
            if pid_full == controle[0][0]:
                arq = os.path.join(r1.AQUI, "prompts", f"exemplo_prompt_{etapa}_v01.txt")
                open(arq, "w", encoding="utf-8").write(prompt); print(arq, len(prompt), "caracteres")
            continue
        out = os.path.join(r1.AQUI, "saidas", etapa); os.makedirs(out, exist_ok=True)
        dest = os.path.join(out, f"{pid_full}.json")
        if os.path.exists(dest):
            print(etapa, pid_full, "já salvo; pulando"); continue
        if r1.gasto_no_log() > r1.TETO_USD:
            raise SystemExit(f"TETO DE CUSTO ATINGIDO: {r1.gasto_no_log():.4f}")
        hoje = datetime.date.today()   # M6: a rodada inteira num só dia (hora local)
        for f in glob.glob(os.path.join(r1.AQUI, "saidas", "R2*", "*.json")) if dia is None else []:
            if datetime.date.fromtimestamp(os.path.getmtime(f)) != hoje:
                raise SystemExit(f"M6: há saída da R2 de outro dia ({f}). Parar.")
        dia = dia or hoje
        if hoje != dia:
            raise SystemExit("M6: o dia virou no meio da rodada. Parar.")
        sis, modelo = r1.sistema(pid, rig), r1.FAMILIAS[fam]
        msgs = [{"role": "system", "content": sis}, {"role": "user", "content": prompt}]
        txt, d, ret = r1.chamar(etapa, pid_full, "principal", modelo, msgs, validador(com_fb), ordem_a + ordem_b, os.path.relpath(dest, r1.AQUI))
        if visto.setdefault(fam, ret) != ret:
            raise SystemExit(f"M6: modelo mudou em {fam}")
        with open(dest, "w", encoding="utf-8") as fh:
            json.dump({"etapa": etapa, "painelista": pid_full, "persona": pid, "familia": fam, "rigidez": rig, "modelo": modelo,
                       "modelo_retornado": ret, "sistema": sis, "ordem_a": ordem_a, "ordem_b": ordem_b, "com_feedback": com_fb,
                       "notas_r1": {i: notas[pid_full][i]["nota"] for i in FASES_ID + CEN_ID}, "prompt_principal": prompt,
                       "bruto_principal": txt, "cego": None, "principal": d,
                       "data_utc": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z"}, fh, ensure_ascii=False, indent=1)
    print("gasto_total_no_log", round(r1.gasto_no_log(), 4))


if __name__ == "__main__":
    main()
