#!/usr/bin/env python3
"""Recalcula os números do artigo a partir dos CSVs, JSONLs e logs, e compara com o valor que o texto vai usar.
Uso (na raiz da disciplina): python3 levantamento/verificar_numeros_v07.py"""
import csv, json, random, re
from collections import Counter
from pathlib import Path
from statistics import median
csv.field_size_limit(10**7)
L, X, O, D = Path("levantamento"), Path("levantamento/execucoes"), Path("outputs/insumos_artigo_v11"), Path("delphi_sintetico")
rd = lambda p: list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))
jl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
um = lambda d, g: next(iter(sorted((X/d).glob(g))))
T = []
def n(sec, nome, calc, esperado, fonte):
    ok = abs(calc-esperado) < 5e-4 if isinstance(calc, float) else calc == esperado
    T.append(dict(secao=sec, numero=nome, valor=calc, esperado=esperado, situacao="confere" if ok else "DIVERGE", arquivo=str(fonte)))
def lido(sec, nome, v, fonte): T.append(dict(secao=sec, numero=nome, valor=v, esperado=v, situacao="⚠ lido do registro, não recalculado", arquivo=str(fonte)))
def kappa(a, b):
    N = len(a); po = sum(x == y for x, y in zip(a, b))/N; ca, cb = Counter(a), Counter(b); pe = sum(ca[k]*cb[k] for k in ca)/N**2
    return (po-pe)/(1-pe) if pe < 1 else 1.0
r1 = lambda x, d=1: round(x, d)
# busca e triagem
S = "Busca e triagem"; p = L/"log_buscas.csv"; lg = rd(p); n(S, "execuções de busca", len(lg), 58, p); n(S, "bases", len({x["base"] for x in lg}), 6, p); n(S, "consultas distintas (execuções finais)", len({(x["base"], x["query_id"]) for x in lg}), 54, p)
c = Counter(x["status"] for x in lg); n(S, "status com falhas/revisar/interrompidas/falhas/completas", "/".join(str(c[k]) for k in ("completed_with_failures", "needs_review", "stopped", "failed", "completed")), "26/16/9/4/3", p)
fin = {}
for x in sorted(lg, key=lambda x: x["data_hora_utc"]): fin[x["base"], x["query_id"]] = x
n(S, "registros avaliados nas 54 execuções finais (log)", sum(int(x["avaliados"]) for x in fin.values()), 2371, p); lido(S, "o mesmo total no relatório de impacto; a diferença de 1 está na execução S4 do OpenAlex (50 no log, 51 no relatório)", 2372, L/"analise_impacto_v01.md"); lido(S, "registros únicos", 2104, L/"analise_impacto_v01.md")
p = um("rescreen_v03_carga_completa", "*_full.jsonl"); f = jl(p); n(S, "registros com resumo triados pelo @3", len(f), 1667, p); c = Counter(x["decision"] for x in f)
n(S, "@3: exclude/manual_review/include", f"{c['exclude']}/{c['manual_review']}/{c['include']}", "1402/196/69", p); T.append(dict(secao=S, numero="sem resumo utilizável (2.104 menos 1.667)", valor=2104-len(f), esperado=437, situacao="⚠ depende de valor lido (2.104)", arquivo=str(p)))
u = json.load(open(um("rescreen_v03_carga_completa", "*_full.uso.json"))); n(S, "tokens de entrada", u["tokens_entrada"], 3169190, "rescreen_v03_carga_completa/*.uso.json"); n(S, "tokens de saída", u["tokens_saida"], 254908, "idem"); n(S, "custo estimado da carga (US$)", r1(u["custo_usd_preco_informado"], 3), 8.887, "idem")
# validação
S = "Validação"; pj = X/"validacao_cega_v01/revisao_cega_validacao_v01_preenchida.csv"; J = {x["doi"].lower() or x["titulo"]: x["julgamento_joao(include|exclude|manual_review)"].strip() for x in rd(pj)}
A3 = {(x.get("doi") or "").lower() or x["title"]: x["decision"] for x in jl(um("validacao_cega_v01/@3_selado", "*pilot.jsonl"))}; k = [i for i in A3 if i in J]  # ordem do JSONL, a mesma do kappa_validacao_v01.py; muda o bootstrap
a, b = [J[i] for i in k], [A3[i] for i in k]
n(S, "pares da validação cega", len(k), 60, pj); n(S, "concordância João e @3", sum(x == y for x, y in zip(a, b)), 57, pj); n(S, "κ João e @3", r1(kappa(a, b), 3), 0.838, pj)
rg = random.Random(20261207); bs = []
for _ in range(5000): ix = [rg.randrange(len(k)) for _ in k]; bs.append(kappa([a[i] for i in ix], [b[i] for i in ix]))
bs.sort(); n(S, "IC 95% bootstrap, limite inferior", r1(bs[125], 3), 0.640, pj); n(S, "IC 95% bootstrap, limite superior", r1(bs[4874], 3), 1.0, pj)
cc = [(x, y) for x, y in zip(a, b) if "manual_review" not in (x, y)]; n(S, "κ complementar, n", len(cc), 49, pj); n(S, "κ complementar", r1(kappa(*zip(*cc)), 3), 1.0, pj)
for v, e in (("v01", .5), ("v02", .4)):
    g = {x["id"]: x["decisao_pipeline"] for x in rd(L/f"kappa_gabarito_{v}.csv")}; h = {x["id"]: x["decisao_joao"] for x in rd(L/f"kappa_decisoes_joao_{v}.csv")}; ks = [i for i in g if h.get(i)]
    n(S, f"κ anterior do perfil @1 ({v})", r1(kappa([h[i] for i in ks], [g[i] for i in ks]), 2), e, L/f"kappa_decisoes_joao_{v}.csv")
lido(S, "calibração do perfil @3", "8/12", L/"calibracao_perfil_v3_comparacao_v01.csv")
# revisão e corpus
S = "Revisão e corpus"; pr = X/"revisao_encaminhados_v01/revisao_encaminhados_v02_joao.csv"; R = rd(pr); DJ, OJ = "DECISAO_JOAO_(incluir/excluir/duvida)", "OBSERVACAO_JOAO"; c = Counter(x[DJ] for x in R)
n(S, "planilha dos 265: excluir/incluir/dúvida", f"{c['excluir']}/{c['incluir']}/{c['duvida']}", "176/48/41", pr); n(S, "encaminhados à revisão", len(R), 265, pr)
pc = X/"textos_completos_v02/corpus_consolidado_v10.csv"; CT = rd(pc); C = {x["ordem"]: x for x in CT if x["ordem"][0] != "E"}; c = Counter(x["status_final"] for x in C.values())
n(S, "via da busca: status final incluir/excluir/dúvida/adjacente", f"{c['incluir']}/{c['excluir']}/{c['duvida']}/{c['adjacente']}", "52/178/27/9", pc)
dup = [x["ordem"] for x in R if re.search("duplic", x[OJ], re.I) and C[x["ordem"]]["status_final"] == "excluir"]; n(S, "duplicatas entre os 265", len(dup), 41, pr); n(S, "obras únicas avaliadas", 265-len(dup), 224, pr); n(S, "excluídas por mérito", c["excluir"]-len(dup), 137, pc)
EX = O/"extracao_165_v02.csv"; E = rd(EX); c = Counter(x["base"] for x in E); n(S, "obras no corpus (busca e auditoria + snowballing)", f"{len(E)}: {sum(x['ordem'][0] != 'E' for x in E)}+{sum(x['ordem'][0] == 'E' for x in E)}", "165: 52+113", EX); n(S, "base da extração, texto completo/resumo", f"{c['texto completo']}/{len(E)-c['texto completo']}", "15/150", EX)
c = Counter(x["status_final"] for x in CT); n(S, "corpus v10, todas as vias: incluir/excluir/dúvida/adjacente/família da obra 5", f"{c['incluir']}/{c['excluir']}/{c['duvida']}/{c['adjacente']}/{c['familia_obra_5']}", "165/209/53/10/1", pc)
bd = Counter(x["base_da_decisao"].startswith("texto completo") for x in C.values() if x["status_final"] == "incluir"); n(S, "base da decisão de inclusão nas 52, texto completo/resumo", f"{bd[True]}/{bd[False]}", "9/43", pc)
PB = O/"bibliometria_v09.csv"; c = Counter(int(x["ano_referencia"]) for x in rd(PB)); n(S, "ano de referência 2020 a 2026", "/".join(str(c[y]) for y in range(2020, 2027)), "12/21/15/18/20/27/52", PB)
B_ = [x for x in rd(PB) if x["origem"] != "snowballing v02"]; ci = [int(x["cit"]) for x in B_ if x["citacoes_openalex"] != ""]; cz = [int(x["cit"] or 0) for x in B_]; n(S, "citações nas 52: obras com dado/mediana/soma/máximo", f"{len(ci)}/{median(cz):.0f}/{sum(cz)}/{max(cz)}", "42/1/492/177", PB)
# auditoria e robustez
S = "Auditoria e robustez"; pa = X/"auditoria_excludes_v01"; aj, ag = rd(pa/"auditoria_60_parecer_joao_v01.csv"), {x["id"]: x[DJ] for x in rd(pa/"auditoria_60_parecer_ia_gpt_v01.csv")}; c = Counter(x[DJ] for x in aj)
n(S, "excluídos auditados: mantidos/dúvida/incluídos", f"{c['excluir']}/{c['duvida']}/{c['incluir']}", "58/1/1", pa/"auditoria_60_parecer_joao_v01.csv"); a, b = [x[DJ] for x in aj], [ag[x["id"]] for x in aj]; n(S, "João e GPT na auditoria, iguais", sum(x == y for x, y in zip(a, b)), 56, pa); n(S, "κ João e GPT na auditoria", r1(kappa(a, b), 3), 0.407, pa)
q = X/"revisao_claude_api_v01/concordancia_v01.json"; z = json.load(open(q))
for g_, par, e, ek in (("A", "claude x joao", 53, .191), ("A", "claude x gpt", 51, .192), ("B", "claude x joao", 146, .339), ("B", "claude x gpt", 118, .212), ("B", "claude x classificador", 99, .132), ("B", "joao x gpt", 139, .360)): n(S, f"parecer cego {g_}, {par}: iguais de {z[g_][par]['n']}", z[g_][par]["iguais"], e, q); n(S, f"parecer cego {g_}, {par}: κ", r1(z[g_][par]["kappa"], 3), ek, q)
n(S, "custo do parecer cego (US$)", r1(sum(json.load(open(X/f"revisao_claude_api_v01/resumo_{i}_v01.json"))["custo_usd"] for i in "AB"), 2), 1.36, X/"revisao_claude_api_v01"); n(S, "obras do referencial (opção C)", len(rd(O/"referencial_opcao_c_v01.csv")), 26, O/"referencial_opcao_c_v01.csv")
for g_, par, e in (("A", "claude x joao", .874), ("A", "joao x gpt", .929), ("B", "claude x joao", .390), ("B", "joao x gpt", .340)): n(S, f"parecer cego {g_}, {par}: AC1", r1(z[g_][par]["AC1"], 3), e, q)
for g_, par, e in (("A", "claude x joao", 88.3), ("B", "claude x joao", 57.5), ("B", "claude x gpt", 46.5), ("B", "joao x gpt", 54.7)): n(S, f"parecer cego {g_}, {par}: acordo (%)", r1(z[g_][par]["bruta"]*100), e, q)
q = pa/"auditoria_excludes_CHAVE_v01.json"; h = json.load(open(q)); n(S, "quadro da auditoria (estratos A, B e C)", h["estratos"]["A"]+h["estratos"]["B"]+h["quadro_C"], 1354, q); n(S, "itens listados para a auditoria", len(h["itens"]), 241, q)
# snowballing
S = "Snowballing, rodada 1 (à parte)"; p = Path("outputs/insumos_artigo_v01/snowballing_v01.csv"); s = rd(p); n(S, "candidatos únicos", len(s), 105, p); n(S, "já entre os 265", sum(x["ja_no_corpus_265"].lower() == "true" for x in s), 5, p)
c = Counter((x["sementes"], x["direcoes"]) for x in s); n(S, "Rohrbeck referências/citantes e Picavet referências/citantes", "/".join(str(c[k]) for k in (("rohrbeck2026", "backward"), ("rohrbeck2026", "forward"), ("picavet2025", "backward"), ("picavet2025", "forward"))), "60/4/23/18", p); ex = [x for x in s if x["ja_no_corpus_265"].lower() != "true"]; n(S, "externos aos 265 e, deles, com resumo", f"{len(ex)}/{sum(bool(x['resumo'].strip()) for x in ex)}", "100/71", p)
p = um("triagem_snowballing_v01", "*_full.jsonl"); c = Counter(x["decision"] for x in jl(p)); n(S, "triados com resumo: include/manual_review/exclude", f"{c['include']}/{c['manual_review']}/{c['exclude']}", "1/7/63", p)
p = Path("outputs/insumos_artigo_v01/triagem_snowballing_decisoes_v01.csv"); c = Counter(x["DECISAO_JOAO"].split()[0].strip(" ,;(") for x in rd(p)); n(S, "decisão do João: incluir/adjacente/excluir", f"{c['incluir']}/{c['adjacente']}/{c['excluir']}", "2/3/3", p)
# snowballing v02
S = "Snowballing ampliado (v02)"; q = X/"snowballing_v02"; fu = json.load(open(q/"funil_coleta_v01.json")); se = rd(q/"sementes_v01.csv"); cd = rd(q/"candidatos_v01.csv"); lim = sum(x["so_citante_de_obra_muito_citada"] == "True" for x in cd)
n(S, "vizinhos únicos/anteriores a 2020/já vistos/repetidos", f"{fu['unicos']}/{fu['antes_2020']}/{fu['ja_vistos']}/{fu['repetido_titulo']}", "3637/1073/127/8", q/"funil_coleta_v01.json"); n(S, "fora por custo (só citantes de obra muito citada)", lim, 1353, q/"candidatos_v01.csv"); n(S, "candidatos", fu["unicos"]-fu["antes_2020"]-fu["ja_vistos"]-fu["repetido_titulo"]-lim, 1076, q); lido(S, "sementes", 56, "outputs/Snowballing_v02_CPS733_v01.md")
tr = {x["abstract_sha256"]: x["decision"] for l in ("lote1", "lote2") for x in jl(next(q.glob(f"*{l}_full.jsonl")))}; nt = sum(len(jl(next(q.glob(f"*{l}_full.jsonl")))) for l in ("lote1", "lote2")); c = Counter(x["decision"] for l in ("lote1", "lote2") for x in jl(next(q.glob(f"*{l}_full.jsonl"))))
n(S, "triados com resumo e sem resumo", f"{nt}/{1076-nt}", "966/110", q); n(S, "@3: exclude/manual_review/include", f"{c['exclude']}/{c['manual_review']}/{c['include']}", "794/104/68", q)
n(S, "custo da triagem (US$)", r1(sum(json.load(open(next(q.glob(f"*{l}_full.uso.json"))))["custo_usd_preco_informado"] for l in ("lote1", "lote2")), 2), 4.80, q)
j, g = rd(q/"revisao_snowballing_v02_joao.csv"), rd(q/"revisao_snowballing_v02_parecer_ia_gpt-6_v01.csv"); a, b = [x[DJ] for x in j], [x[DJ] for x in g]; c = Counter(a); n(S, "decisão do João: incluir/excluir/dúvida", f"{c['incluir']}/{c['excluir']}/{c['duvida']}", "115/31/26", q)
n(S, "João e GPT, iguais de 172", sum(x == y for x, y in zip(a, b)), 110, q); n(S, "κ João e GPT", r1(kappa(a, b), 3), 0.422, q); z2 = X/"classificacao_114_v02"; cf, bl = rd(z2/"conferencia_opcao_A_v02_decisaoJoao.csv"), rd(z2/"aceite_em_bloco_v02_aceitoJoao.csv")
n(S, "classificações: lista das 64 confirmada em conjunto/aceitas em bloco", f"{sum(x['CONFIRMA_(sim/nao)'] == 'sim' for x in cf)}/{len(bl)}", "64/50", z2); n(S, "classificações alteradas pelo João", sum(bool(x["SE_NAO_QUAL_(conforme/divida/indeterminado/nao_aplicavel/fora_do_corpus)"]) for x in cf), 0, z2)
# síntese
S = "Síntese"; p = O/"sintese_casos_v12.csv"; s = [x for x in rd(p) if x["grupo"] == "corpus"]; c = Counter(x["veredito"] for x in s)
n(S, "conforme/dívida/indeterminado/não aplicável", f"{c['conforme']}/{c['divida']}/{c['indeterminado']}/{c['nao_aplicavel']}", "39/15/89/22", p); n(S, "obras com dívida", ";".join(sorted((x["ordem"] for x in s if x["veredito"] == "divida"), key=lambda o: (o[0] == "E", int(o.lstrip("E"))))), "29;67;111;124;146;230;E006;E007;E029;E033;E056;E062;E118;E129;E133", p)
c = Counter(f for x in s for f in re.findall(r"F\d", x["fases"])); n(S, "obras por fase, F1 a F9", "/".join(str(c[f"F{i}"]) for i in range(1, 10)), "5/55/69/68/9/27/41/12/5", p); c = Counter(x["mecanismo"] for x in s); n(S, "mecanismo ausente/risco/contestação/n.d./ambos", "/".join(str(c[q]) for q in ("ausente", "risco", "contestacao", "nd", "ambos")), "49/54/29/19/14", p)
for via, f_, e_ in (("busca e auditoria", lambda x: x["origem"] != "snowballing v02", "19/6/23/4"), ("snowballing", lambda x: x["origem"] == "snowballing v02", "20/9/66/18")): c = Counter(x["veredito"] for x in s if f_(x)); n(S, f"conforme/dívida/indeterminado/não aplicável, {via}", f"{c['conforme']}/{c['divida']}/{c['indeterminado']}/{c['nao_aplicavel']}", e_, p)
c = Counter(x["veredito"] for x in s if x["desempate"] == "sim"); n(S, "indeterminadas que dependem do desempate", c["indeterminado"], 24, p)
k = [x for x in s if x["foco_competencias"] == "s"]; c = Counter(x["veredito"] for x in k); n(S, "foco em competências: total e conforme/dívida/indeterminado", f"{len(k)}: {c['conforme']}/{c['divida']}/{c['indeterminado']}", "14: 3/4/7", p)
p = O/"mapa_2x2_v11.csv"; m = rd(p); c = Counter(x["delegacao"]+"+"+x["verificacao"] for x in m); n(S, "mapa 2×2: total", len(m), 54, p); n(S, "comp+rob/comp+fra/alta+rob/alta+fra", "/".join(str(c[q]) for q in ("comp+rob", "comp+fra", "alta+rob", "alta+fra")), "14/22/10/8", p)
p = O/"fw_final_v10.csv"; w = rd(p); an = Counter(v for v in {x["no"]: x["ordem_anel"] for x in w}.values()); n(S, "Futures Wheel: nós de 1ª/2ª/3ª ordem", f"{an['1']}/{an['2']}/{an['3']}", "5/11/4", p); n(S, "Futures Wheel: evidências", sum(bool(x["obra_ordem"]) for x in w), 36, p); n(S, "Futures Wheel: obras", len({x["obra_ordem"] for x in w}-{""}), 14, p)
# recalcula a dívida a partir de nível e teto; até a v06 só se conferia a coluna pronta, e a mistura de unidades em C4 passou
p = O/"cenarios_2035_v02.csv"; ce = rd(p); acima = [x for x in ce if int(x["nivel_provavel"]) > int(x["teto"])]; hip = [x for x in acima if not (x["nivel_3_em_subtarefa_mecanica"] == "admitido" and x["nivel_provavel"] == "3")]
tm = {x["fase_id"]: int(re.search(r"\d", x[next(k for k in x if "teto" in k or "nivel" in k)])[0]) for x in rd(O/"matriz_delegacao_v05.csv")}
CD = {c: sum(x["cenario"] == c for x in acima) for c in ("C1", "C2", "C3", "C4")}; CH = {c: sum(x["cenario"] == c for x in hip) for c in CD}
n(S, "fases com dívida em C1/C2/C3/C4, recalculadas de nível e teto (de 9)", "/".join(map(str, CD.values())), "0/0/8/8", p); n(S, "o mesmo, com o nível 3 só em subtarefas mecânicas em F2, F4 e F9", "/".join(map(str, CH.values())), "0/0/8/5", p)
n(S, "colunas de dívida iguais ao recálculo", all((x["divida"] == "true") == (x in acima) and (x["divida_se_nivel_3_so_em_subtarefa"] == "true") == (x in hip) for x in ce), True, p)
n(S, "tetos de C1 e C3 iguais aos da matriz; C2 e C4 só mudam em F3", all(int(x["teto"]) == tm[x["fase"]]+(x["fase"] == "F3" and x["maturidade_verificacao"] == "alta") for x in ce), True, p)
inf = [set(x["nivel_obs"].split(";"))-{"nd", "", "—"} for x in s]; lv = Counter("nd" if not v else min(v) if len(v) == 1 and min(v) in ("1", "2", "3") else "misto" for v in inf); n(S, "nível: n.d./só 1/só 2/só 3/misto", "/".join(str(lv[q]) for q in ("nd", "1", "2", "3", "misto")), "103/14/13/14/21", O/"sintese_casos_v12.csv")
ve = {x["ordem"]: x["veredito"] for x in s}; c = Counter(x["delegacao"] for x in m if ve[x["obra_ordem"]] == "divida"); n(S, "dívidas em delegação alta/validação humana", f"{c['alta']}/{c['comp']}", "15/0", p)
c = Counter(x["mecanismo"] for x in s if x["veredito"] == "indeterminado"); n(S, "indeterminadas: ausente/risco/n.d.", f"{c['ausente']}/{c['risco']}/{c['nd']}", "43/30/12", O/"sintese_casos_v12.csv")
c = Counter(x["mecanismo"] for x in s if x["veredito"] == "divida"); n(S, "dívidas: risco/ausente/outros", f"{c['risco']}/{c['ausente']}/{15-c['risco']-c['ausente']}", "9/5/1", O/"sintese_casos_v12.csv")
pares = len({(x["no"], x["obra_ordem"]) for x in w if x["obra_ordem"]}); n(S, "Futures Wheel: pares de nó e obra", pares, 34, O/"fw_final_v10.csv")
# Delphi
S = "AI Delphi"; lgs = [D/"log_delphi.csv", D/"log_delphi_v02.csv"]; al = [x for q in lgs for x in rd(q)]; n(S, "custo total (US$)", r1(sum(float(x["custo_usd"] or 0) for x in al), 2), 17.23, "delphi_sintetico/log_delphi*.csv"); c = {e: len({x["saida"] for x in rd(lgs[1]) if x["etapa"] == e and x["valido"] == "sim"}) for e in ("R1", "R2", "R2_controle", "R3", "base", "reteste")}
n(S, "chamadas válidas por etapa, contagem de saídas distintas", "/".join(str(v) for v in c.values()), "72/72/18/72/9/18", lgs[1])
esp = {1: None, 2: None, 3: "100.0/100.0/100.0/72.2/95.8/95.8/88.9/100.0/84.7/0.0/0.0/100.0/80.6"}; cons = []
for r in (1, 2, 3):
    p = D/f"analise/R{r}_v01/a_consenso_global.csv"; q = rd(p); cons.append(sum(x["status_70"] != "sem_consenso" for x in q)); rl = {}
    for x in rd(D/f"analise/R{r}_v01/respostas_longas.csv"): rl.setdefault(x["item"], []).append(float(x.get("nota") or x.get("valor") or x.get("resposta")))
    n(S, f"R{r}: % 4 e 5 recalculado das respostas bate com o consenso", all(abs(sum(v >= 4 for v in rl[x["item"]])/len(rl[x["item"]])-float(x["p45"])) < 1e-9 and median(rl[x["item"]]) == float(x["mediana"]) for x in q), True, p)
    if esp[r]: n(S, "R3: % 4 e 5, F1 a F9 e C1 a C4", "/".join(str(r1(float({y['item']: y for y in q}[i]["p45"])*100)) for i in [f"F{j}" for j in range(1, 10)]+[f"C{j}" for j in range(1, 5)]), esp[r], p)
n(S, "itens com consenso em R1/R2/R3 (de 13)", "/".join(map(str, cons)), "9/10/12", D/"analise")
p = D/"analise/R1_v01/f_cego_vs_matriz.csv"; q = [x for x in rd(p) if x["item"].startswith("F")]; n(S, "medianas cegas iguais à matriz (de 9)", sum(float(x["mediana_cego"]) == float(x["nivel_matriz"]) for x in q), 9, p); n(S, "acerto por painelista, mínimo e máximo (%)", f"{min(float(x['igual']) for x in q)*100:.1f}/{max(float(x['igual']) for x in q)*100:.1f}", "62.5/88.9", p)
p = D/"analise/R2_convergencia_v01/m1_manada.csv"; q = rd(p); n(S, "manada R2: com feedback/controle/ruído do reteste (%)", "/".join(str(r1(float(q[i]["pct_direcao_mediana"]))) for i in (1, 2, 3)), "19.2/4.7/14.1", p)
p = D/"analise/R3_convergencia_v01/mudancas_global.csv"; q = rd(p)[0]; n(S, "R3: respostas que mudaram e, delas, rumo à mediana (%)", f"{float(q['pct_mudou']):.1f}/{float(q['pct_direcao_entre_mudancas']):.1f}", "19.3/90.6", p)
p = D/"analise/R1_v01/d_reteste_por_familia.csv"; n(S, "reteste idêntico Claude/Gemini/GPT (%)", "/".join(str(r1(float(x["iguais"])*100)) for x in rd(p)), "75.6/69.2/82.1", p)
n(S, "reteste com diferença de até 1 ponto (%)", "/".join(str(r1(float(x["ate_1"])*100)) for x in rd(p)), "98.7/96.2/97.4", p); p = D/"analise/R2_convergencia_v01/m5_motivo_declarado.csv"; q = {x["motivo"]: int(x["n"]) for x in rd(p) if x["braco"].startswith("com") and x["mudou_real"] == "sim"}; n(S, "motivo declarado de quem mudou: argumento/reconsideração/grupo", f"{q['argumento_novo']}/{q['reconsideracao_propria']}/{q['posicao_do_grupo']}", "185/21/6", p)
p = D/"analise/R3_v01/m3_decomposicao_variancia.csv"; q = {x["item"]: x for x in rd(p)}; n(S, "variância em F4 pela rigidez e em C1 pela família (%)", f"{float(q['F4']['share_rigidez'])*100:.1f}/{float(q['C1']['share_familia'])*100:.1f}", "64.7/48.3", p)
q = {x["item"]: x for x in rd(D/"analise/R3_v01/a_consenso_global.csv")}; n(S, "R3: % 1 e 2 em C1/C2", f"{float(q['C1']['p12'])*100:.1f}/{float(q['C2']['p12'])*100:.1f}", "51.4/87.5", D/"analise/R3_v01/a_consenso_global.csv")
# referências
b = (O/"refs.bib").read_text(encoding="utf-8"); y = [int(v) for v in re.findall(r"\byear\s*=\s*[{\"]?(\d{4})", b)]; n("Referências", "entradas no refs.bib", len(re.findall(r"^@", b, re.M)), 228, O/"refs.bib"); n("Referências", "de 2017 em diante", sum(v >= 2017 for v in y), 213, O/"refs.bib")
# texto do artigo: compara o que está escrito com os dados. Até a v05 só os dados eram conferidos, e um 41 antigo ficou na Conclusão
S = "Texto do artigo"; A = Path("monografia/artigo_v07"); s = [x for x in rd(O/"sintese_casos_v12.csv") if x["grupo"] == "corpus"]
TX = {q.name: re.sub(r"\s+", " ", q.read_text(encoding="utf-8")) for q in [A/"main.tex", *sorted((A/"secoes").glob("*.tex")), *sorted((A/"tabelas").glob("*.tex"))]}
V = Counter(x["veredito"] for x in s); comp = [x for x in s if x["foco_competencias"] == "s"]; VC = Counter(x["veredito"] for x in comp); FC = Counter(f for x in comp for f in x["fases"].split(";"))
des = sum(x["desempate"] == "sim" for x in s); mp = rd(O/"mapa_2x2_v11.csv"); alta = [x for x in mp if x["delegacao"] == "alta"]; txt = sum(x["base"] == "texto completo" for x in rd(O/"extracao_165_v02.csv"))
risco = sum(x["veredito"] == "divida" and x["mecanismo"] == "risco" for x in s); obras_fw = len({x["obra_ordem"] for x in rd(O/"fw_final_v10.csv")}-{""}); mc = Counter(x["mecanismo"] for x in comp if x["veredito"] == "indeterminado")
def tx(arq, nome, rx, *esp):
    a = re.findall(rx, TX[arq]); n(S, f"{arq}: {nome}", " | ".join("/".join(x) if isinstance(x, tuple) else x for x in a) or "não encontrado", "/".join(map(str, esp)), A/arq)
tx("main.tex", "resumo, conformes/indeterminadas/não aplicáveis/dívidas", r"Do corpus, (\d+) obras são conformes, (\d+) indeterminadas e (\d+) não aplicáveis; (\d+) apresentam", V["conforme"], V["indeterminado"], V["nao_aplicavel"], V["divida"])
tx("main.tex", "abstract, conformes/indeterminadas/não aplicáveis/dívidas", r"corpus, (\d+) works are conforming, (\d+) undetermined, and (\d+) not applicable; (\d+) carry", V["conforme"], V["indeterminado"], V["nao_aplicavel"], V["divida"])
tx("resultados.tex", "conformes/dívidas/indeterminadas/não aplicáveis", r"São (\d+) conformes, (\d+) com dívida de coordenação, (\d+) indeterminadas e (\d+) não aplicáveis", V["conforme"], V["divida"], V["indeterminado"], V["nao_aplicavel"])
tx("resultados.tex", "desempate e divisão alternativa", r"se as (\d+) obras que dependem dele contassem como dívida, a divisão passaria a (\d+), (\d+), (\d+) e (\d+)", des, V["conforme"], V["divida"]+des, V["indeterminado"]-des, V["nao_aplicavel"])
tx("resultados.tex", "competências, total/conformes/dívidas/indeterminadas", r"pequena: (\d+) das 165 obras, das quais (\d+) são conformes, (\d+) têm dívida e (\d+) são indeterminadas", len(comp), VC["conforme"], VC["divida"], VC["indeterminado"])
n(S, "competências, obras em F4/F7/F3/F5/F1/F9", "/".join(str(FC[f]) for f in ("F4", "F7", "F3", "F5", "F1", "F9")), "7/7/1/1/0/0", O/"sintese_casos_v12.csv"); n(S, "competências, indeterminadas sem verificação/só risco/ambos", f"{mc['ausente']}/{mc['risco']}/{mc['ambos']}", "5/1/1", O/"sintese_casos_v12.csv")
tx("resultados.tex", "mapa, dívidas entre as de delegação alta", r"descrito\. As (\d+) dívidas estão entre as (\d+) obras", V["divida"], len(alta))
tx("resultados.tex", "obras da Futures Wheel", r"apoiam-se em (\d+) obras", obras_fw)
tx("apendices.tex", "mapa, total", r"posiciona as (\d+) obras", len(mp)); tx("apendices.tex", "legenda do mapa", r"Mapa 2\$\\times\$2 das (\d+) obras", len(mp))
tx("metodologia.tex", "desempate", r"alcança (\d+) obras, identificadas", des); tx("discussao.tex", "desempate", r"as (\d+) obras do desempate", des)
tx("discussao.tex", "indeterminadas", r"As (\d+) indeterminadas", V["indeterminado"]); tx("discussao.tex", "base no resumo", r"Em (\d+) das 165 obras, a classificação usou só o resumo", 165-txt)
tx("conclusao.tex", "conformes/dívidas", r"165 obras, (\d+) foram classificadas como conformes e (\d+) como portadoras", V["conforme"], V["divida"]); tx("conclusao.tex", "indeterminadas", r"maior grupo, com (\d+),", V["indeterminado"])
tx("tab_fw.tex", "dívidas só com verificação de risco", r"\((\d+) das (\d+) dívidas", risco, V["divida"])
X9 = {"oito": 8, "cinco": 5, "eight": 8, "five": 5}
def tc(arq, nome, rx, *esp):
    a = [tuple(X9.get(y, y) for y in (x if isinstance(x, tuple) else (x,))) for x in re.findall(rx, TX[arq])]; n(S, f"{arq}: {nome}", " | ".join("/".join(map(str, x)) for x in a) or "não encontrado", "/".join(map(str, esp)), A/arq)
tc("main.tex", "resumo, dívida nos cenários", r"dívida em (\w+) das nove fases\. Com verificação madura, esse número só cai, para (\w+), se", CD["C4"], CH["C4"]); tc("main.tex", "abstract, dívida nos cenários", r"debt in (\w+) of the nine phases\. With mature verification, the number falls, to (\w+), only if", CD["C4"], CH["C4"])
tc("resultados.tex", "C3", r"Há dívida em (\d) das 9 fases", CD["C3"]); tc("resultados.tex", "C4", r"dívida continua em (\d) fases.*?restam (\d) \(F3", CD["C4"], CH["C4"]); tc("conclusao.tex", "cenários", r"dívida em (\w+) das nove fases\. A verificação madura só reduz esse número, para (\w+), se", CD["C4"], CH["C4"])
tx("resultados.tex", "QL1, só nível 1/2/3/misto", r"outras 62, (\d+) operam apenas no nível 1, (\d+) apenas no 2, (\d+) apenas no 3 e (\d+) combinam", lv["1"], lv["2"], lv["3"], lv["misto"])
jv = 60-sum(x["em_validacao_60"] == "sim" for x in rd(X/"revisao_encaminhados_v01/encaminhamentos_base_v01.csv")); tx("apendices.tex", "excluídos já julgados na validação e retirados do quadro", r"(\d+) já tinham sido julgados na validação cega\. Os (\d+) do estrato", jv, h["estratos"]["C"]-h["quadro_C"])
n(S, "marcador PENDENTE", sum("\\pend{" in v.split("newcommand", 1)[-1].replace("{\\pend}", "") for v in TX.values()), 0, A)
# números de versões anteriores que não podem reaparecer
velho = r"\b(?:41|38) (?:obras )?(?:são |foram classificadas como )?conformes|\b18 (?:com dívida|dívidas)|\b87 (?:obras|indeterminadas)|com 87,|\b23 obras|\b5[69] obras (?:conformes|posic)|\b(?:41|38) works|87 undetermined|\b18 carry"
n(S, "números de versões anteriores no texto", "; ".join(f"{k}: {m}" for k, v in TX.items() for m in re.findall(velho, v)) or "nenhum", "nenhum", A)
with open(O/"numeros_artigo_v07.csv", "w", encoding="utf-8", newline="") as h: w = csv.DictWriter(h, fieldnames=list(T[0]), lineterminator="\n"); w.writeheader(); w.writerows(T)
md = ["# Números do artigo, com valor e arquivo de origem (v07)", "", "Gerado por `levantamento/verificar_numeros_v07.py`. Não editar à mão.", ""]
for sec in dict.fromkeys(t["secao"] for t in T): md += [f"## {sec}", "", "| Número | Valor | Situação | Arquivo |", "|---|---|---|---|"] + [f"| {t['numero']} | {t['valor']} | {t['situacao']} | `{t['arquivo']}` |" for t in T if t["secao"] == sec] + [""]
(O/"numeros_artigo_v07.md").write_text("\n".join(md), encoding="utf-8")
print(Counter(t["situacao"] for t in T)); [print(t) for t in T if t["situacao"] == "DIVERGE"]
