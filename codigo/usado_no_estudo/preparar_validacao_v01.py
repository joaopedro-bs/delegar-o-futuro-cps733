"""CPS733 — prepara (v01): resumos incorporados, alvo da recuperação, elegíveis e amostra cega n=60.
Não chama modelo, não lê o banco. Polars. Saídas novas; nada é sobrescrito."""
import json, re, unicodedata, random, hashlib, csv, sys
from pathlib import Path
import polars as pl
AQUI = Path(__file__).resolve().parent
RUNS = Path.home() / "mnt/slr-rag-agentic-pipeline/.pipeline-runs"
SEED = 7330601
N = 60
def nt(t):  # idêntica a rescreen_profile.norm_title (chave de registro do re-screen)
    return re.sub(r"\W+", "", (t or "").lower())
REJEITADOS = {"10.31175/hi.2023.02.01": "resumo recuperado descreve outro assunto (crimes na invasão da Ucrânia); não corresponde ao título",
              "10.32388/t8yf4y": "item é parecer de revisão por pares (Qeios, regra no_study); o resumo é do artigo revisado, não do parecer"}
plan = pl.read_csv(AQUI / "execucoes/rescreen_v01/rescreen_cps733_delegacao_v2_dry-run_20261207T004048Z_plano.csv", infer_schema_length=0)
v = pl.read_csv("/tmp/verif23.csv", infer_schema_length=0).filter(pl.col("in491") == "true")
v1 = pl.read_csv(AQUI / "sem_resumo_v01.csv", infer_schema_length=0)
v1 = v1.with_columns(pl.col("doi").fill_null("").str.to_lowercase().alias("d"))
inc, rej = [], []
for r in v.iter_rows(named=True):
    row = v1.filter(pl.col("d") == r["doi"]).row(0, named=True)
    base = {"doi": row["doi"], "titulo": row["titulo"], "resumo": row["resumo"], "fonte_resumo": row["fonte_resumo"],
            "pares_run_candidate": row["pares_run_candidate"], "origem_arquivo": "sem_resumo_v01.csv",
            "verificacao_doi_run": "ok", "verificacao_titulo_run": "ok (similaridade 1,00)", "sobreposicao_lexical_titulo_resumo": r["ov"]}
    if r["doi"] in REJEITADOS: rej.append({**base, "motivo_nao_incorporado": REJEITADOS[r["doi"]]})
    else: inc.append(base)
pl.DataFrame(inc).write_csv(AQUI / "resumos_incorporados_v01.csv")
pl.DataFrame(rej).write_csv(AQUI / "resumos_nao_incorporados_v01.csv")
print("incorporados", len(inc), "nao incorporados", len(rej))
# elegíveis
usable = plan.filter(pl.col("resumo_utilizavel") == "True")["record_key"].to_list()
nov = []
for r in inc:
    d = r["doi"].strip().lower(); nov.append(d)
assert not (set(nov) & set(usable)), "sobreposição com os 1.613"
assert len(set(nov)) == len(nov)
elegiveis = sorted(set(usable) | set(nov))
print("elegiveis", len(elegiveis), "=", len(usable), "+", len(nov))
excl = {l.strip() for l in open(AQUI / "execucoes/validacao_cega_v01/chaves_excluidas_da_amostra_nova.txt") if l.strip()}
pop = [k for k in elegiveis if k not in excl]
print("exclusoes dentro dos elegiveis", len(elegiveis) - len(pop), "de", len(excl), "populacao", len(pop))
rng = random.Random(SEED)
amostra = rng.sample(pop, N)
out = AQUI / "execucoes/validacao_cega_v01"
(out / "amostra_validacao_v01_chaves.txt").write_text("\n".join(amostra) + "\n")
h = hashlib.sha256((out / "amostra_validacao_v01_chaves.txt").read_bytes()).hexdigest()
(out / "elegiveis_v02_chaves.txt").write_text("\n".join(elegiveis) + "\n")
json.dump({"gerado_antes_de_qualquer_decisao_do_perfil_3": True, "seed": SEED, "n": N, "metodo": "random.Random(seed).sample(populacao_ordenada, n) — amostra aleatória simples sem reposição",
           "populacao": len(pop), "elegiveis": len(elegiveis), "exclusoes_aplicadas": len(elegiveis) - len(pop),
           "sha256_chaves": h}, open(out / "amostra_validacao_v01_sorteio.json", "w"), indent=2, ensure_ascii=False)
# alvo da recuperação (nunca tentados + tentativa incompleta), fora da regra no_study
sys.path.insert(0, str(AQUI)); from regra_pareceres import classificar
cache = json.load(open(AQUI / ".cache_resumos_v01.json"))
IND = ["openalex_doi", "crossref_doi", "s2_doi", "openalex", "semantic_scholar", "crossref", "doaj", "openaire", "core"]
pairs, title, doi, queries = {}, {}, {}, {}
for rid in [l.strip() for l in open(AQUI / "runs_finais_v01.txt") if l.strip()]:
    d = json.load(open(RUNS / f"{rid}.json")); q = d["config"]["query"]
    for a in d["articles"]:
        k = (a.get("doi") or "").strip().lower() or "T:" + nt(a.get("title"))
        pairs.setdefault(k, []).append(f"{rid}:{a['candidate_key']}"); title.setdefault(k, a.get("title") or ""); doi.setdefault(k, (a.get("doi") or "").strip().lower()); queries.setdefault(k, set()).add(q)
sem = [k for k in plan.filter(pl.col("resumo_utilizavel") == "False")["record_key"].to_list() if k.lower() not in set(nov)]
ck = {k.lower(): v for k, v in cache.items()}
alvo, cont = [], {"nunca": 0, "incompleta": 0, "completa_sem_hit": 0, "regra_no_study": 0, "ja_tem_hit_no_cache": 0}
for k in sem:
    t = title.get(k, ""); cls = classificar(t, doi.get(k, ""))
    c = ck.get(k.lower())
    if cls == "regra": cont["regra_no_study"] += 1; continue
    if c is None: cont["nunca"] += 1; estado = "nunca"
    else:
        pres = [n for n in IND if n in c]; err = [n for n in pres if str(c[n][0]).startswith("erro")]
        if any(c[n][0] == "hit" for n in c): cont["ja_tem_hit_no_cache"] += 1; continue
        if len(pres) == 9 and not err: cont["completa_sem_hit"] += 1; continue
        cont["incompleta"] += 1; estado = "incompleta"
    alvo.append({"doi": doi.get(k, ""), "titulo": t, "consultas": " | ".join(sorted(queries.get(k, []))), "fonte_resumo": "", "resumo": "",
                 "sugestao_modelo": "", "confianca": "", "criterios": "", "justificativa_modelo": "", "decisao_joao": "", "justificativa_joao": "",
                 "pares_run_candidate": " ".join(pairs[k])})
pl.DataFrame(alvo).write_csv(AQUI / "sem_resumo_alvo_v02.csv")
print("alvo", len(alvo), cont)
