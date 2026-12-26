"""AI Delphi sintético da CPS733 — Rodada 3 (feedback global da R2, 72 painelistas, sem braço controle). Versão v01.
Protocolo_AI_Delphi_CPS733_v03, seção 4: gatilho atingido na R2 (analise/R2_convergencia_v01/gatilho_R3.json);
R3 aprovada pelo João em 21/12/2026. Só roda em dia diferente do da R2 (M6). Reusa rodar_delphi_r2_v01.py sem alterá-lo.
    python .../rodar_delphi_r3_v01.py --seco   (feedback e exemplo de prompt; nada pago)
    python .../rodar_delphi_r3_v01.py
Mesmo instrumento e mesmas regras da R2; o painelista vê a própria nota da R2 e o feedback da R2.
Única mudança técnica: limite de saída de 12.000 tokens (na R2 uma resposta do Gemini foi cortada em 8.000)."""
import datetime, glob, json, os, random, sys
import rodar_delphi_v02 as r1
import rodar_delphi_r2_v01 as r2

r1.MAX_TOKENS = 12000
r1.logar = lambda row: r2._logar({**row, "script": os.path.basename(__file__)})
ARQ_FEEDBACK = os.path.join(r1.AQUI, "prompts", "feedback_R3_v01.json")
SAIDA = os.path.join(r1.AQUI, "saidas", "R3")
TROCAS = [("SEGUNDA RODADA\nVocê já respondeu a este instrumento na primeira rodada. Abaixo, para cada item, está a nota que você deu,",
           "TERCEIRA RODADA\nVocê já respondeu a este instrumento nas duas rodadas anteriores. Abaixo, para cada item, está a nota que você deu na segunda rodada,", 1),
          ("sua nota na rodada 1:", "sua nota na rodada 2:", 13),
          ("em relação à sua nota da rodada 1", "em relação à sua nota da rodada 2", 1)]


def dias(etapa):
    return {datetime.date.fromtimestamp(datetime.datetime.fromisoformat(json.load(open(f, encoding="utf-8"))["data_utc"].replace("Z", "+00:00")).timestamp())
            for f in glob.glob(os.path.join(r1.AQUI, "saidas", etapa, "*.json"))}


def main():
    seco = "--seco" in sys.argv
    fases = r1.carregar_fases()
    notas = {}
    for f in sorted(glob.glob(os.path.join(r1.AQUI, "saidas", "R2", "*.json"))):
        x = json.load(open(f, encoding="utf-8"))
        notas[x["painelista"]] = {i["id"]: i for i in x["principal"]["itens"]}
    if len(notas) != 72:
        raise SystemExit(f"R2 incompleta: {len(notas)} de 72")
    fb = r2.montar_feedback(notas)
    if os.path.exists(ARQ_FEEDBACK):
        if json.load(open(ARQ_FEEDBACK, encoding="utf-8")) != fb:
            raise SystemExit("feedback recalculado difere do salvo; parar")
    else:
        json.dump(fb, open(ARQ_FEEDBACK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dia = datetime.date.today()
    if not seco:
        if dia in dias("R2"):
            raise SystemExit("M6: a R2 foi hoje; a R3 precisa ser em outro dia. Parar.")
        if dias("R3") - {dia}:
            raise SystemExit("M6: há saída da R3 de outro dia. Parar.")
        os.makedirs(SAIDA, exist_ok=True)
    visto = {}
    for pid_full, pid, fam, rig in r1.painelistas("R1"):
        rnd = random.Random(f"{r1.SEMENTE}|R3|{pid_full}")
        ordem_a, ordem_b = rnd.sample(r2.FASES_ID, 9), rnd.sample(r2.CEN_ID, 4)
        prompt = r2.prompt_r2(fases, ordem_a, ordem_b, notas[pid_full], fb)
        for de, para, n in TROCAS:
            if prompt.count(de) != n:
                raise SystemExit(f"texto da R2 mudou: {de[:40]!r} aparece {prompt.count(de)}x, esperado {n}")
            prompt = prompt.replace(de, para)
        if seco:
            arq = os.path.join(r1.AQUI, "prompts", "exemplo_prompt_R3_v01.txt")
            open(arq, "w", encoding="utf-8").write(prompt); print(arq, len(prompt), "caracteres"); break
        dest = os.path.join(SAIDA, f"{pid_full}.json")
        if os.path.exists(dest):
            print("R3", pid_full, "já salvo; pulando"); continue
        if r1.gasto_no_log() > r1.TETO_USD:
            raise SystemExit(f"TETO DE CUSTO ATINGIDO: {r1.gasto_no_log():.4f}")
        if datetime.date.today() != dia:
            raise SystemExit("M6: o dia virou no meio da rodada. Parar.")
        sis, modelo = r1.sistema(pid, rig), r1.FAMILIAS[fam]
        msgs = [{"role": "system", "content": sis}, {"role": "user", "content": prompt}]
        txt, d, ret = r1.chamar("R3", pid_full, "principal", modelo, msgs, r2.validador(True), ordem_a + ordem_b, os.path.relpath(dest, r1.AQUI))
        if visto.setdefault(fam, ret) != ret:
            raise SystemExit(f"M6: modelo mudou em {fam}")
        with open(dest, "w", encoding="utf-8") as fh:
            json.dump({"etapa": "R3", "painelista": pid_full, "persona": pid, "familia": fam, "rigidez": rig, "modelo": modelo,
                       "modelo_retornado": ret, "sistema": sis, "ordem_a": ordem_a, "ordem_b": ordem_b, "com_feedback": True,
                       "notas_r2": {i: notas[pid_full][i]["nota"] for i in r2.FASES_ID + r2.CEN_ID}, "prompt_principal": prompt,
                       "bruto_principal": txt, "cego": None, "principal": d,
                       "data_utc": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z"}, fh, ensure_ascii=False, indent=1)
    print("gasto_total_no_log", round(r1.gasto_no_log(), 4))


if __name__ == "__main__":
    main()
