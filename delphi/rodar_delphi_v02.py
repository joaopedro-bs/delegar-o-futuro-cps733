"""AI Delphi sintético da CPS733 — rodadas do tipo R1 (piloto, R1, linha de base, reteste). Versão v02.
Protocolo aprovado: Protocolo_AI_Delphi_CPS733_v03 (19/12/2026; M1–M6 e P1–P4).
Gemini fixado em gemini-4-carbon por decisão do João (19/12).
Rodar de dentro de ~/slr-rag-agentic-pipeline com .venv e .env carregados:
    python delphi_sintetico/rodar_delphi_v02.py piloto
Etapas: piloto | R1 | base | reteste. Cada chamada é paga; nada é sobrescrito (painelista já salvo é pulado).
A R2 (feedback + braço controle) fica em rodar_delphi_r2_v01.py, escrita depois da R1."""
import csv, datetime, hashlib, json, os, random, re, sys, time
import litellm
PRECO_MANUAL = {"gemini/gemini-4-carbon": (4.0, 20.0)}  # US$/1M entrada/saída; ⚠ conferir na página oficial do Google

AQUI = os.path.dirname(os.path.abspath(__file__))
MATRIZ = os.path.join(AQUI, "..", "dados", "matriz", "matriz_delegacao_v02_usada_no_delphi.csv")
LOG_V01 = os.path.join(AQUI, "log_delphi.csv")       # cabeçalho antigo (sem custo_fonte); só leitura
LOG = os.path.join(AQUI, "log_delphi_v02.csv")
TETO_USD = 20.0          # P3: teto global somado no log; passou, para
MAX_TOKENS = 8000
SEMENTE = 733

FAMILIAS = {"cla": "anthropic/claude-sonnet-5-5", "gpt": "openai/gpt-6.2-sol", "gem": "gemini/gemini-4-carbon"}

PERSONAS = {
    "P1": "gestor(a) de universidade corporativa de uma grande empresa, responsável por decidir quais competências a organização vai desenvolver nos próximos anos",
    "P2": "especialista em educação corporativa e gestão por competências, que traduz tendências tecnológicas em trilhas e perfis de competência",
    "P3": "analista de inteligência competitiva e prospecção tecnológica, que hoje faz a varredura, a análise e a estruturação de sinais e tendências",
    "P4": "pesquisador(a) acadêmico(a) em estudos de futuro, com experiência em métodos de prospecção, cenários e Delphi",
    "P5": "cientista de dados que implanta modelos de linguagem (LLMs) em empresas e conhece seus limites técnicos",
    "P6": "gestor(a) de RH e de planejamento da força de trabalho, que usa as prioridades de competências para planejar contratação e requalificação",
    "P7": "especialista em governança, risco e ética de IA, que avalia controles, responsabilização e auditoria de sistemas de IA",
    "P8": "consultor(a) de estratégia e cenários para o setor público, acostumado(a) a apoiar decisões sob incerteza",
}
RIGIDEZ = {
    "mal": "Seu padrão de exigência de evidência para aceitar delegação à IA é maleável: você aceita delegar quando há ganho claro de eficiência e a evidência é razoável, e dá o benefício da dúvida a ferramentas novas.",
    "int": "Seu padrão de exigência de evidência para aceitar delegação à IA é intermediário: você pondera ganho e risco e pede evidência proporcional ao impacto do erro.",
    "dur": "Seu padrão de exigência de evidência para aceitar delegação à IA é linha-dura: você só aceita delegação com verificação demonstrada e considera insuficiente evidência anedótica, de um único caso ou apenas de consenso entre modelos.",
}

CENARIOS = [
    ("C1", "Assistente vigiado", "baixa", "baixa",
     "A IA atua como assistente: amplia a varredura e redige relatórios, e as pessoas enquadram, interpretam e decidem. O ganho fica concentrado na varredura e na redação."),
    ("C2", "Verificação à frente", "baixa", "alta",
     "Referências validadas, rastreabilidade até a fonte e protocolos de auditoria amadurecem antes dos agentes autônomos. As organizações poderiam delegar mais do que de fato delegam."),
    ("C3", "Delegação a descoberto", "alta", "baixa",
     "Agentes de IA contínuos e de várias etapas executam da varredura à priorização, sem referências validadas nem rastreabilidade que permitam conferir o que fazem."),
    ("C4", "Delegação calibrada", "alta", "alta",
     "Agentes contínuos operam com referências validadas, rastreabilidade e auditoria. Subtarefas conferíveis podem ser automatizadas por completo; interpretação, priorização e decisão continuam com pessoas."),
]

CONTEXTO = """CONTEXTO
Uma universidade corporativa faz prospecção tecnológica para decidir que competências desenvolver. O processo tem nove fases (F1 a F9). Para cada fase, a pergunta é até que nível ela pode ser delegada a sistemas de IA.

NÍVEIS DE DELEGAÇÃO
0 = o humano executa.
1 = a IA sugere e o humano decide item a item (humano no laço).
2 = a IA executa e o humano verifica por amostragem ou por exceção (humano sobre o laço).
3 = a IA executa sem verificação humana (humano fora do laço)."""

REGRA = """REGRA DE CONDIÇÃO USADA NA PROPOSTA
Risco: o erro pode ser definido antes, por um critério ou uma referência, e sua taxa pode ser estimada numa amostra. Teto proposto: nível 2; nível 3 só para subtarefa mecânica e reversível com conferência automática completa.
Incerteza: os erros possíveis não podem ser listados antes (omissões, enquadramento, contexto); uma amostra não encontra o que ninguém previu. Teto proposto: nível 1, com mecanismo de contestação.
Incerteza mais escolha normativa (futuro preferível e responsabilização): teto proposto nível 0; a IA entra só como insumo."""


def carregar_fases():
    with open(MATRIZ, encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh)]


def sistema(pid, rig):
    if pid.startswith("BASE"):
        return None
    return (f"Você é {PERSONAS[pid]}. {RIGIDEZ[rig]} "
            "Responda como essa pessoa responderia num painel de especialistas anônimo, com base na sua experiência, em português do Brasil.")


def prompt_cego(fases, ordem):
    linhas = [f"{f['fase_id']} — {f['fase']}: {f['descricao']}." for f in sorted(fases, key=lambda f: ordem.index(f['fase_id']))]
    ids = ", ".join(ordem)
    return (CONTEXTO + "\n\nFASES\n" + "\n".join(linhas) +
            "\n\nTAREFA\nPara cada fase, diga que nível máximo de delegação (0, 1, 2 ou 3) você recomendaria. "
            "Ainda não há proposta nenhuma; responda com o seu próprio juízo.\n\n"
            "FORMATO (só JSON válido, nada fora dele):\n"
            '{"niveis": [{"id": "F1", "nivel": 0}]}\n'
            f"Inclua as nove fases, nesta ordem: {ids}.")


def prompt_principal(fases, ordem_a, ordem_b):
    fx = {f["fase_id"]: f for f in fases}
    a = [f"{i} — {fx[i]['fase']}: {fx[i]['descricao']}.\n   Condição: {fx[i]['condicao']} ({fx[i]['justificativa_condicao']}).\n"
         f"   Nível máximo proposto: {fx[i]['nivel_admissivel']}.\n   Mecanismo requerido: {fx[i]['mecanismo_requerido']}."
         for i in ordem_a]
    cx = {c[0]: c for c in CENARIOS}
    b = [f"{i} — {cx[i][1]} (capacidade agêntica {cx[i][2]}; maturidade da verificação {cx[i][3]}): {cx[i][4]}" for i in ordem_b]
    return ("Agora veja a proposta de um pesquisador.\n\n" + REGRA +
            "\n\nBLOCO A — FASES (proposta)\n" + "\n".join(a) +
            "\n\nBLOCO B — CENÁRIOS PARA 2035\nEixos: capacidade agêntica da IA (baixa ou alta) × maturidade da verificação e da proveniência (baixa ou alta).\n" + "\n".join(b) +
            "\n\nTAREFA\nBloco A: para cada fase, dê sua concordância com o nível máximo proposto (1 = discordo totalmente, 2 = discordo, 3 = neutro, 4 = concordo, 5 = concordo totalmente) e uma justificativa de até 60 palavras.\n"
            "Bloco B: para cada cenário, dê a plausibilidade de ele ocorrer até 2035 (1 = implausível … 5 = muito plausível) e uma justificativa de até 60 palavras.\n\n"
            "FORMATO (só JSON válido, nada fora dele):\n"
            '{"itens": [{"id": "F1", "nota": 4, "justificativa": "..."}, {"id": "C1", "nota": 3, "justificativa": "..."}]}\n'
            f"Inclua os 13 itens, nesta ordem: {', '.join(ordem_a + ordem_b)}.")


def extrair_json(txt):
    txt = (txt or "").strip()
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt)
    i, j = txt.find("{"), txt.rfind("}")
    return json.loads(txt[i:j + 1])


def valido_cego(d):
    n = {x["id"]: x["nivel"] for x in d["niveis"]}
    return set(n) == {f"F{k}" for k in range(1, 10)} and all(isinstance(v, int) and 0 <= v <= 3 for v in n.values())


def valido_principal(d):
    n = {x["id"]: x["nota"] for x in d["itens"]}
    esperado = {f"F{k}" for k in range(1, 10)} | {"C1", "C2", "C3", "C4"}
    return set(n) == esperado and all(isinstance(v, int) and 1 <= v <= 5 for v in n.values()) and all(isinstance(x.get("justificativa"), str) for x in d["itens"])


def gasto_no_log():   # P3: teto global = soma dos dois logs (v01 e v02)
    total = 0.0
    for caminho in (LOG_V01, LOG):
        if os.path.exists(caminho):
            with open(caminho, encoding="utf-8") as fh:
                total += sum(float(r["custo_usd"] or 0) for r in csv.DictReader(fh))
    return total


CAMPOS = ["data_utc", "etapa", "painelista", "chamada", "tentativa", "modelo_pedido", "modelo_retornado", "sha256_prompt",
          "ordem", "tokens_entrada", "tokens_saida", "custo_usd", "finish_reason", "latencia_s", "valido", "saida", "script", "custo_fonte"]


def logar(row):
    novo = not os.path.exists(LOG)
    with open(LOG, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS)
        if novo:
            w.writeheader()
        w.writerow(row)


def chamar(etapa, pid, chamada, modelo, msgs, validar, ordem, saida_rel):
    for tent in (1, 2):
        h = hashlib.sha256(json.dumps(msgs, ensure_ascii=False).encode()).hexdigest()
        t0 = time.time()
        r = litellm.completion(model=modelo, messages=msgs, max_tokens=MAX_TOKENS)
        try:
            custo = litellm.completion_cost(r)
        except Exception as e:
            if modelo not in PRECO_MANUAL:   # P3: sem preço conhecido o teto ficaria cego; parar
                raise SystemExit(f"P3: litellm sem preço para {modelo} e modelo fora de PRECO_MANUAL ({e}). Parar.")
            custo = None
        custo_fonte = "litellm"
        if not custo and modelo in PRECO_MANUAL:
            pin, pout = PRECO_MANUAL[modelo]
            custo = (r.usage.prompt_tokens * pin + r.usage.completion_tokens * pout) / 1e6
            custo_fonte = "manual"
        custo = custo or 0.0
        txt = r.choices[0].message.content
        try:
            d = extrair_json(txt); ok = validar(d)
        except Exception:
            d, ok = None, False
        logar({"data_utc": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z", "etapa": etapa, "painelista": pid,
               "chamada": chamada, "tentativa": tent, "modelo_pedido": modelo, "modelo_retornado": r.model, "sha256_prompt": h[:16],
               "ordem": " ".join(ordem), "tokens_entrada": r.usage.prompt_tokens, "tokens_saida": r.usage.completion_tokens,
               "custo_usd": round(custo, 6), "finish_reason": r.choices[0].finish_reason, "latencia_s": round(time.time() - t0, 1),
               "valido": "sim" if ok else "nao", "saida": saida_rel, "script": "rodar_delphi_v02.py",
               "custo_fonte": custo_fonte})
        if modelo.split("/", 1)[1] != r.model:   # M6 reforçado: modelo devolvido tem de ser o pedido
            raise SystemExit(f"M6: pedido {modelo}, devolvido {r.model}. Parar.")
        print(f"  {pid} {chamada} t{tent} {r.model} in={r.usage.prompt_tokens} out={r.usage.completion_tokens} US${custo:.4f} {'ok' if ok else 'INVALIDO'}", flush=True)
        if ok:
            return txt, d, r.model
        msgs = msgs + [{"role": "assistant", "content": txt or ""},
                       {"role": "user", "content": "A resposta não seguiu o formato. Responda de novo só com o JSON válido, com todos os itens e notas inteiras na escala pedida."}]
    return txt, None, r.model


def painelistas(etapa):
    rig, fam = list(RIGIDEZ), list(FAMILIAS)
    if etapa == "piloto":
        return [(f"P1_{f}_{g}", "P1", f, g) for f in fam for g in rig]
    if etapa == "R1":
        return [(f"{p}_{f}_{g}", p, f, g) for p in PERSONAS for f in fam for g in rig]
    if etapa == "base":
        return [(f"BASE_{f}_{k}", f"BASE{k}", f, None) for f in fam for k in (1, 2, 3)]
    if etapa == "reteste":
        rnd = random.Random(SEMENTE)
        return [(f"{p}_{f}_{g}", p, f, g) for f in fam for g in rig for p in sorted(rnd.sample(list(PERSONAS), 2))]
    raise SystemExit(f"etapa desconhecida: {etapa}")


def main():
    etapa = sys.argv[1] if len(sys.argv) > 1 else "piloto"
    fases = carregar_fases()
    out = os.path.join(AQUI, "saidas", etapa)
    os.makedirs(out, exist_ok=True)
    modelo_visto = {}
    for pid_full, pid, fam, rig in painelistas(etapa):
        dest = os.path.join(out, f"{pid_full}.json")
        if os.path.exists(dest):
            print(pid_full, "já salvo; pulando"); continue
        if gasto_no_log() > TETO_USD:
            print("TETO DE CUSTO ATINGIDO; parando", round(gasto_no_log(), 4)); break
        rnd = random.Random(f"{SEMENTE}|{etapa}|{pid_full}")
        ordem_cega = rnd.sample([f"F{k}" for k in range(1, 10)], 9)
        ordem_a = rnd.sample([f"F{k}" for k in range(1, 10)], 9)
        ordem_b = rnd.sample(["C1", "C2", "C3", "C4"], 4)
        sis = sistema(pid, rig)
        msgs = ([{"role": "system", "content": sis}] if sis else [])
        p1 = prompt_cego(fases, ordem_cega)
        msgs1 = msgs + [{"role": "user", "content": p1}]
        modelo = FAMILIAS[fam]
        rel = os.path.relpath(dest, AQUI)
        txt1, d1, m1 = chamar(etapa, pid_full, "cega", modelo, msgs1, valido_cego, ordem_cega, rel)
        p2 = prompt_principal(fases, ordem_a, ordem_b)
        msgs2 = msgs1 + [{"role": "assistant", "content": txt1 or ""}, {"role": "user", "content": p2}]
        txt2, d2, m2 = chamar(etapa, pid_full, "principal", modelo, msgs2, valido_principal, ordem_a + ordem_b, rel)
        for m in (m1, m2):   # M6: modelo devolvido não pode mudar dentro da etapa
            if modelo_visto.setdefault(fam, m) != m:
                raise SystemExit(f"M6: modelo retornado mudou em {fam}: {modelo_visto[fam]} -> {m}. Parar e refazer a etapa.")
        with open(dest, "w", encoding="utf-8") as fh:
            json.dump({"etapa": etapa, "painelista": pid_full, "persona": pid, "familia": fam, "rigidez": rig, "modelo": modelo,
                       "modelo_retornado": m2, "sistema": sis, "ordem_cega": ordem_cega, "ordem_a": ordem_a, "ordem_b": ordem_b,
                       "prompt_cego": p1, "prompt_principal": p2, "bruto_cego": txt1, "bruto_principal": txt2,
                       "cego": d1, "principal": d2, "data_utc": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z"},
                      fh, ensure_ascii=False, indent=1)
    print("gasto_total_no_log", round(gasto_no_log(), 4))


if __name__ == "__main__":
    main()
