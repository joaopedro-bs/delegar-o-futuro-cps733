#!/usr/bin/env python3
"""Recalcula, a partir dos dados deste repositório, os principais números do artigo.
Uso (na raiz do repositório): python3 codigo/conferir_numeros.py
Só usa a biblioteca padrão. Se os dados mudarem, a saída muda junto; nada é comparado com valores fixos."""
import csv, json, random
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
D, S = RAIZ / "dados", RAIZ / "dados" / "selecao"


def ler(p):
    with open(p, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def kappa(a, b):
    n = len(a)
    ca, cb = Counter(a), Counter(b)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum(ca[k] * cb[k] for k in ca) / n**2
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def linha(nome, valor):
    print(f"  {nome}: {valor}")


def contar(regs, campo, ordem=None):
    c = Counter(x[campo] for x in regs)
    return ", ".join(f"{k} {c[k]}" for k in (ordem or sorted(c)))


print("Busca e triagem")
log = ler(S / "log_buscas.csv")
finais = {(x["base"], x["query_id"]): x for x in sorted(log, key=lambda x: x["data_hora_utc"])}
linha("execuções, bases e consultas finais", f"{len(log)}, {len({x['base'] for x in log})}, {len(finais)}")
linha("registros avaliados nas execuções finais", sum(int(x["avaliados"]) for x in finais.values()))
for nome, arq in (("busca", "triagem_busca"), ("snowballing", "triagem_snowballing")):
    t = ler(S / f"{arq}.csv")
    linha(f"triagem, {nome}", f"{len(t)} resumos; {contar(t, 'decisao')}")

print("Validação e auditoria")
v = ler(S / "validacao_cega_60.csv")
a, b = [x["autor"] for x in v], [x["classificador"] for x in v]
rng, bs = random.Random(20261207), []
for _ in range(5000):
    ix = [rng.randrange(len(v)) for _ in v]
    bs.append(kappa([a[i] for i in ix], [b[i] for i in ix]))
bs.sort()
linha("validação cega", f"{sum(x == y for x, y in zip(a, b))} de {len(v)} iguais; kappa {kappa(a, b):.3f} (IC 95% {bs[125]:.3f} a {bs[4874]:.3f})")
au = ler(S / "auditoria_excluidos_60.csv")
linha("auditoria dos excluídos, decisão do autor", contar(au, "decisao_autor"))
linha("auditoria, kappa autor e GPT", f"{kappa([x['decisao_autor'] for x in au], [x['parecer_gpt'] for x in au]):.3f}")

print("Revisão dos encaminhados")
for nome in ("busca", "snowballing"):
    r = ler(S / f"revisao_encaminhados_{nome}.csv")
    linha(nome, f"{len(r)}; decisão do autor: {contar(r, 'decisao_autor')}; status final: {contar(r, 'status_final')}")
    if nome == "snowballing":
        linha("kappa autor e GPT", f"{kappa([x['decisao_autor'] for x in r], [x['parecer_gpt'] for x in r]):.3f}")

print("Corpus")
c = ler(D / "corpus" / "corpus.csv")
linha("obras por via", contar(c, "via"))
linha("base da classificação", contar(c, "base_da_classificacao"))
CL = ["conforme", "dívida de coordenação", "indeterminado", "não aplicável"]
linha("classificação", contar(c, "classificacao", CL))
for via in sorted({x["via"] for x in c}):
    linha(f"classificação, {via}", contar([x for x in c if x["via"] == via], "classificacao", CL))
fases = Counter(f for x in c for f in x["fases"].split(";") if f.startswith("F"))
linha("obras por fase", ", ".join(f"F{i} {fases[f'F{i}']}" for i in range(1, 10)))
linha("verificação", contar(c, "verificacao"))
m = ler(D / "mapa_2x2" / "mapa_2x2.csv")
linha("mapa 2x2", f"{len(m)} obras; " + ", ".join(f"{k[0]}+{k[1]} {n}" for k, n in sorted(Counter((x['delegacao'], x['verificacao']) for x in m).items())))

print("Cenários e Futures Wheel")
cen = ler(D / "cenarios" / "cenarios_2035.csv")
acima = [x for x in cen if int(x["nivel_provavel"]) > int(x["teto"])]
restrito = [x for x in acima if not (x["nivel_3_em_subtarefa_mecanica"] == "admitido" and x["nivel_provavel"] == "3")]
for nome, regs in (("fases com dívida, de 9", acima), ("o mesmo, com o nível 3 só em subtarefas mecânicas", restrito)):
    z = Counter(x["cenario"] for x in regs)
    linha(nome, ", ".join(f"C{i} {z[f'C{i}']}" for i in range(1, 5)))
colunas = all((x["divida"] == "true") == (x in acima) and (x["divida_se_nivel_3_so_em_subtarefa"] == "true") == (x in restrito) for x in cen)
linha("colunas de dívida iguais ao recálculo", "sim" if colunas else "não")
matriz = {x["fase_id"]: int(x["nivel_admissivel"]) for x in ler(D / "matriz" / "matriz_delegacao.csv")}
muda = [f"{x['cenario']} {x['fase']} ({matriz[x['fase']]} para {x['teto']})" for x in cen if int(x["teto"]) != matriz[x["fase"]]]
linha("tetos diferentes dos da matriz", ", ".join(muda) or "nenhum")
w = ler(D / "futures_wheel" / "futures_wheel.csv")
nos = Counter({x["no"]: x["ordem_anel"] for x in w}.values())
linha("nós de 1ª, 2ª e 3ª ordem", f"{nos['1']}, {nos['2']}, {nos['3']}; evidências {sum(bool(x['obra_id']) for x in w)}")

print("AI Delphi")
for r in ("R1", "R2", "R3"):
    notas = {}
    arqs = sorted((RAIZ / "delphi" / "saidas" / r).glob("*.json"))
    for f in arqs:
        for i in json.loads(f.read_text(encoding="utf-8"))["principal"]["itens"]:
            notas.setdefault(i["id"], []).append(int(i["nota"]))

    def quartil(xs, q):
        xs = sorted(xs)
        p = q * (len(xs) - 1)
        k = int(p)
        return xs[k] + (p - k) * (xs[min(k + 1, len(xs) - 1)] - xs[k])

    def consenso(xs):
        alto, baixo = sum(x >= 4 for x in xs) / len(xs), sum(x <= 2 for x in xs) / len(xs)
        return max(alto, baixo) >= 0.70 and quartil(xs, 0.75) - quartil(xs, 0.25) <= 1

    sem = sorted(k for k, xs in notas.items() if not consenso(xs))
    linha(r, f"{len(arqs)} painelistas; {len(notas) - len(sem)} de {len(notas)} itens com consenso; sem consenso: {', '.join(sem) or 'nenhum'}")
custo = sum(float(x["custo_usd"] or 0) for n in ("log_delphi", "log_delphi_v02") for x in ler(RAIZ / "delphi" / f"{n}.csv"))
linha("custo registrado (US$)", f"{custo:.2f}")
