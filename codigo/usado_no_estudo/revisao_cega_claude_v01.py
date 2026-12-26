# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.25,<3"]
# ///
"""Revisão cega com um modelo Claude, via API da Anthropic, dos dois conjuntos da triagem CPS733.
  A = 60 registros da auditoria dos excluídos; B = 265 encaminhados (os 11 com em_validacao_60 = sim ficam em branco).

Uso (na pasta levantamento/):
  uv run revisao_cega_claude_v01.py verificar            # sem custo: credencial e acesso ao modelo
  uv run revisao_cega_claude_v01.py piloto               # 5 chamadas por conjunto + custo estimado do total
  uv run revisao_cega_claude_v01.py rodar                # o restante; retoma do checkpoint e gera os CSVs
Opções: --conjunto A|B|AB  --modelo ID  --effort low|medium|high  --teto US$  --precos ENTRADA SAIDA LEITURA_CACHE

Cegamento: só abre o CSV de entrada, o YAML do perfil, os prompts e o próprio checkpoint. Ao modelo vão apenas os campos de
CAMPOS (lista positiva): nada do classificador, das sugestões anteriores, da prioridade, da ordem ou dos IDs.
Sem fallback de modelo: se a resposta vier de outro modelo, a execução para. Credencial: só pelo ambiente, nunca em arquivo do repo."""
import argparse, concurrent.futures as cf, csv, datetime, hashlib, io, json, os, re, sys, threading
from pathlib import Path

csv.field_size_limit(10_000_000)
AQUI = Path(__file__).resolve().parent
EXEC = AQUI / "execucoes"
YAML = Path.home() / "slr-rag-agentic-pipeline/config/review_profiles/cps733_delegacao_v3.yaml"
PROMPTS = AQUI / "prompts_revisao_claude_v01"
LOGS = EXEC / "revisao_claude_api_v01"
D, O = "DECISAO_JOAO_(incluir/excluir/duvida)", "OBSERVACAO_JOAO"
CONJ = {
    "A": dict(entrada=EXEC / "auditoria_excludes_v01/auditoria_excludes_CEGA_60_v01.csv", saida="auditoria_60_parecer_ia_claude_v{:02d}.csv",
              prompt="prompt_A_auditoria_60_v01.md", id="id", n=60),
    "B": dict(entrada=EXEC / "revisao_encaminhados_v01/revisao_encaminhados_v01.csv", saida="revisao_encaminhados_v02_ia_claude_v{:02d}.csv",
              prompt="prompt_B_encaminhados_265_v01.md", id="ordem", n=265),
}
CAMPOS = {"A": ("titulo", "resumo"), "B": ("titulo", "ano", "venue", "autores", "doi", "tipo_publicacao", "idioma", "resumo")}
# US$ por milhão de tokens: entrada, saída, leitura de cache (escrita de cache de 5 min = 1,25 x entrada). Tabela de 10/12/2026.
PRECOS = {"claude-sonnet-5-5": (2, 10, .10), "claude-sonnet-5-6": (2, 10, .10), "claude-opus-5-5": (4, 20, .20), "claude-opus-5-6": (4, 20, .20)}
MAX_TOKENS, TENTATIVAS, PARALELO = 12_000, 3, 4
DECISOES = ("incluir", "excluir", "duvida")
CODIGOS = {"A": ("no_ai_component", "outside_foresight", "forecasting_only_numeric", "no_study")}
CODIGOS["B"] = CODIGOS["A"] + ("duplicata", "fora_do_periodo")


class Pare(Exception):
    """Condição que encerra a execução (teto, credencial, modelo trocado)."""


def agora(): return datetime.datetime.now().astimezone().isoformat(timespec="seconds")
def sha(b): return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


# ---------- CSV ----------
def ler(p):
    bruto = p.read_bytes()
    r = csv.DictReader(io.StringIO(bruto.decode("utf-8-sig"), newline=""))
    linhas = list(r)
    return bruto, r.fieldnames, linhas


def serializar(bruto, campos, linhas):
    """Mesmo BOM e mesmo fim de linha da entrada."""
    s = io.StringIO(newline="")
    w = csv.DictWriter(s, campos, lineterminator="\r\n" if bruto.split(b"\n", 1)[0].endswith(b"\r") else "\n")
    w.writeheader(); w.writerows(linhas)
    return (b"\xef\xbb\xbf" if bruto.startswith(b"\xef\xbb\xbf") else b"") + s.getvalue().encode("utf-8")


# ---------- unidades de julgamento ----------
def alertas_de_dados(r):
    """Só problemas do resumo ou do DOI; o aviso de título repetido vira grupo, sem expor a ordem."""
    return [a.strip() for a in r.get("alertas", "").split("|") if a.strip() and "titulo repetido" not in a]


def unidades(conj, linhas):
    """A: um registro por chamada. B: um registro ou um grupo de títulos repetidos; selados só entram como contexto."""
    if conj == "A":
        return [[(r, True)] for r in linhas]
    por, pai = {r["ordem"]: r for r in linhas}, {r["ordem"]: r["ordem"] for r in linhas}
    def raiz(x):
        while pai[x] != x: x = pai[x]
        return x
    for r in linhas:
        m = re.search(r"titulo repetido em ordem ([\d,]+)", r["alertas"])
        for o in (m[1].split(",") if m else []):
            if o in por: pai[raiz(r["ordem"])] = raiz(o)
    grupos = {}
    for r in linhas:
        grupos.setdefault(raiz(r["ordem"]), []).append((r, r["em_validacao_60"].strip().lower() != "sim"))
    return [g for g in grupos.values() if any(j for _, j in g)]


def mensagem(conj, u):
    regs = []
    for i, (r, julgar) in enumerate(u, 1):
        x = {"rotulo": f"Registro {i}"}
        if conj == "B": x["papel"] = "julgar" if julgar else "contexto"
        x.update({c: r[c] for c in CAMPOS[conj]})
        if conj == "B": x["alertas_de_dados"] = alertas_de_dados(r)
        regs.append(x)
    return json.dumps({"registros": regs}, ensure_ascii=False, indent=1)


def sistema(conj):
    # comentários do YAML citam registros já julgados: não vão para o modelo
    y = "\n".join(l for l in YAML.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
    return (PROMPTS / CONJ[conj]["prompt"]).read_text(encoding="utf-8") + "\n<perfil_congelado_yaml>\n" + y + "\n</perfil_congelado_yaml>\n"


def esquema(conj):
    p = {"rotulo": {"type": "string"}, "decisao": {"type": "string", "enum": list(DECISOES)}, "observacao": {"type": "string"},
         "trecho_literal": {"type": "string"}, "codigo_exclusao": {"type": "string", "enum": ["nenhum", *CODIGOS[conj]]}, "mantem_rotulo": {"type": "string"}}
    item = {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}
    return {"type": "object", "properties": {"itens": {"type": "array", "items": item}}, "required": ["itens"], "additionalProperties": False}


# ---------- validação da resposta ----------
def norm(s): return re.sub(r"\s+", " ", s).strip()


def conferir(conj, u, itens):
    """Devolve {id: campos} ou levanta ValueError. Rótulos viram ordem/DOI só aqui, fora do modelo."""
    rot = {f"Registro {i}": r for i, (r, _) in enumerate(u, 1)}
    esperados = [f"Registro {i}" for i, (_, j) in enumerate(u, 1) if j]
    if sorted(x["rotulo"] for x in itens) != sorted(esperados): raise ValueError("rótulos devolvidos não batem com os pedidos")
    dup = {x["rotulo"] for x in itens if x["codigo_exclusao"] == "duplicata"}
    out = {}
    for x in itens:
        r, d, obs, cod = rot[x["rotulo"]], x["decisao"], norm(x["observacao"]), x["codigo_exclusao"]
        if d not in DECISOES: raise ValueError(f"decisão inválida: {d}")
        if (d == "excluir") != (cod != "nenhum"): raise ValueError("código de exclusão incoerente com a decisão")
        info = {"decisao": d, "codigo_exclusao": cod}
        if conj == "B":
            inicio = {"incluir": ("Incluo porque",), "excluir": ("Excluo por duplicata; mantenho",) if cod == "duplicata" else ("Excluo porque",),
                      "duvida": ("Mantenho dúvida porque",)}[d]
            if not obs.startswith(inicio): raise ValueError(f"observação deveria começar com {inicio}")
            for n, q in sorted(rot.items(), reverse=True): obs = re.sub(rf"\b{n}\b", f"ordem {q['ordem']}", obs, flags=re.I)
            if cod == "duplicata":
                m = x["mantem_rotulo"]
                if m not in rot or m == x["rotulo"] or m in dup: raise ValueError("duplicata sem versão mantida válida")
                info["mantida"] = rot[m]["ordem"]
                doi = rot[m]["doi"].strip()
                obs += f" [Versão mantida: ordem {rot[m]['ordem']}" + (f", DOI {doi}]" if doi else ", sem DOI]")
            t = norm(x["trecho_literal"]).strip('"“”')
            if t and t in norm(r["resumo"]): obs += f' Trecho: "{t}"'
            elif t: info["trecho_descartado"] = t  # não é cópia exata do resumo
        info["observacao"] = obs
        out[r[CONJ[conj]["id"]]] = info
    return out


# ---------- custo e checkpoint ----------
class Livro:
    """Registro de todas as chamadas (inclusive falhas) e guarda do teto. O teto soma os dois conjuntos e as execuções anteriores."""
    def __init__(self, precos, teto):
        self.pe, self.ps, self.pc = precos; self.teto = teto; self.reserva = 0.0; self.trava = threading.Lock()
        LOGS.mkdir(parents=True, exist_ok=True)
        self.linhas = [json.loads(l) for p in sorted(LOGS.glob("chamadas_[AB]_v01.jsonl")) for l in p.read_text(encoding="utf-8").splitlines()]
        self.gasto = sum(l["custo_usd"] for l in self.linhas)
    def feitos(self): return {l["chave"]: l for l in self.linhas if l["ok"]}
    def custo(self, u):
        return (u["input_tokens"] * self.pe + u["cache_creation_input_tokens"] * self.pe * 1.25 + u["cache_read_input_tokens"] * self.pc + u["output_tokens"] * self.ps) / 1e6
    def reservar(self, chars):
        pior = (chars / 2 * self.pe * 1.25 + MAX_TOKENS * self.ps) / 1e6
        with self.trava:
            if self.gasto + self.reserva + pior > self.teto:
                raise Pare(f"teto de US$ {self.teto:.2f}: gasto US$ {self.gasto:.4f}; a próxima chamada poderia passar do limite")
            self.reserva += pior
        return pior
    def fechar(self, conj, pior, linha=None):
        with self.trava:
            self.reserva -= pior
            if linha:
                self.gasto += linha["custo_usd"]; self.linhas.append(linha)
                with open(LOGS / f"chamadas_{conj}_v01.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps(linha, ensure_ascii=False) + "\n")


def parametros(conj, u, a):
    return dict(model=a.modelo, max_tokens=MAX_TOKENS, system=[{"type": "text", "text": sistema(conj), "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": mensagem(conj, u)}], thinking={"type": "adaptive"},
                output_config={"effort": a.effort, "format": {"type": "json_schema", "schema": esquema(conj)}})


def chave(w):
    """Conteúdo do pedido + IDs: há registros com título e resumo idênticos, e cada um é julgado na própria chamada."""
    conj, u, p = w
    return sha(json.dumps([conj, [r[CONJ[conj]["id"]] for r, _ in u], p], ensure_ascii=False, sort_keys=True))


def julgar(cli, livro, conj, u, p):
    """Até TENTATIVAS chamadas. Falha persistente deixa a unidade pendente: nunca vira 'duvida' inventada."""
    import anthropic
    for t in range(1, TENTATIVAS + 1):
        pior = livro.reservar(len(p["system"][0]["text"]) + len(p["messages"][0]["content"]))
        linha = None
        try:
            m = cli.messages.create(**p)
            uso = {k: getattr(m.usage, k) or 0 for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")}
            linha = {"data": agora(), "conjunto": conj, "chave": chave((conj, u, p)), "ids": [r[CONJ[conj]["id"]] for r, j in u if j], "tentativa": t,
                     "modelo_pedido": p["model"], "modelo_resposta": m.model, "effort": p["output_config"]["effort"], "sdk": anthropic.__version__,
                     "id_resposta": m.id, "stop_reason": m.stop_reason, "uso": uso, "custo_usd": livro.custo(uso), "ok": False}
            if m.model != p["model"]: linha["erro"] = "modelo diferente do pedido"; raise Pare(f"a resposta veio de {m.model}, não de {p['model']}")
            if m.stop_reason != "end_turn": linha["erro"] = f"stop_reason {m.stop_reason}"
            else:
                try:
                    linha["resultado"] = conferir(conj, u, json.loads("".join(b.text for b in m.content if b.type == "text"))["itens"])
                    linha["ok"] = True
                except (ValueError, KeyError) as e: linha["erro"] = f"resposta inválida: {e}"
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError, anthropic.NotFoundError, anthropic.BadRequestError) as e:
            raise Pare(f"{type(e).__name__}: {e.message}")
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:  # o SDK já tentou de novo sozinho
            print(f"  aviso {conj}: {type(e).__name__}", file=sys.stderr)
        finally:
            livro.fechar(conj, pior, linha)
        if linha and linha["ok"]: return True
    return False


def executar(cli, livro, trabalhos):
    """A primeira chamada de cada conjunto vai sozinha, para gravar o cache do prompt; as demais, em paralelo."""
    feitos = livro.feitos(); falta = [w for w in trabalhos if chave(w) not in feitos]
    print(f"{len(trabalhos)} chamadas no plano, {len(trabalhos) - len(falta)} já no checkpoint")
    for conj in "AB":
        lote = [w for w in falta if w[0] == conj]
        if not lote: continue
        julgar(cli, livro, *lote[0])
        with cf.ThreadPoolExecutor(PARALELO) as ex:
            fs = [ex.submit(julgar, cli, livro, *w) for w in lote[1:]]
            try:
                for n, f in enumerate(cf.as_completed(fs), 2):
                    f.result()
                    if n % 20 == 0 or n == len(lote): print(f"  {conj}: {n}/{len(lote)}, gasto acumulado US$ {livro.gasto:.4f}")
            except Pare:
                for f in fs: f.cancel()
                raise


def amostra(ws, k):
    """k unidades espaçadas por igual na lista: fixas, sem olhar o conteúdo."""
    return [ws[i * len(ws) // k] for i in range(min(k, len(ws)))]


def estimar(livro, trabalhos):
    """Extrapola o uso real do piloto por caractere de entrada e por registro."""
    feitos, total = livro.feitos(), livro.gasto
    for conj in "AB":
        ws = [w for w in trabalhos if w[0] == conj]; ok = [(w, feitos[chave(w)]) for w in ws if chave(w) in feitos]
        falta = [w for w in ws if chave(w) not in feitos]
        if not falta: continue
        if not ok: raise Pare(f"sem piloto do conjunto {conj} com este modelo, effort e prompt: rode 'piloto' antes")
        car = lambda w: len(w[2]["messages"][0]["content"])
        ent = sum(l["uso"]["input_tokens"] for _, l in ok) / sum(car(w) for w, _ in ok)
        sai = sum(l["uso"]["output_tokens"] for _, l in ok) / sum(len(l["ids"]) for _, l in ok)
        cac = max(l["uso"]["cache_read_input_tokens"] + l["uso"]["cache_creation_input_tokens"] for _, l in ok)
        nreg = sum(j for w in falta for _, j in w[1])
        c = (sum(map(car, falta)) * ent * livro.pe + len(falta) * cac * livro.pc + cac * livro.pe * 1.25 + nreg * sai * livro.ps) / 1e6
        print(f"  {conj}: faltam {len(falta)} chamadas ({nreg} registros), ~{sai:.0f} tokens de saída por registro, estimativa US$ {c:.2f}")
        total += c
    print(f"Total estimado (já gasto + restante): US$ {total:.2f}; teto US$ {livro.teto:.2f}")
    return total


# ---------- saída ----------
def validar(conj, bruto, campos, linhas, novo):
    """Relê os bytes gerados e confere o que o prompt pede."""
    c2 = csv.DictReader(io.StringIO(novo.decode("utf-8-sig"), newline="")); n2 = list(c2)
    assert c2.fieldnames == campos and len(n2) == len(linhas) == CONJ[conj]["n"], "colunas ou contagem mudaram"
    por = {r[CONJ[conj]["id"]]: r for r in n2}
    for a, b in zip(linhas, n2):
        assert all(a[k] == b[k] for k in campos if k not in (D, O)), "conteúdo preexistente mudou"
        if a.get("em_validacao_60", "").strip().lower() == "sim": assert b[D] == b[O] == "", "registro selado foi preenchido"; continue
        assert b[D] in DECISOES, f"decisão inválida em {b[CONJ[conj]['id']]}"
        if conj == "B":
            assert b[O], "observação obrigatória vazia"
            if b[O].startswith("Excluo por duplicata"):
                m = re.search(r"\[Versão mantida: ordem (\d+)", b[O]); assert m and m[1] in por, "duplicata sem versão mantida"
                assert not por[m[1]][O].startswith("Excluo por duplicata"), "versão mantida também excluída por duplicata"


def montar(conj, dados, livro, trabalhos, a):
    bruto, campos, linhas = dados; feitos = livro.feitos(); res, faltam = {}, []
    for w in trabalhos:
        c, u, _ = w
        if c != conj: continue
        l = feitos.get(chave(w))
        if l: res.update(l["resultado"])
        else: faltam += [r[CONJ[conj]["id"]] for r, j in u if j]
    if faltam: print(f"{conj}: CSV não gerado; pendentes por falha: {faltam}. Rode de novo para retomar."); return False
    novas = [{**r, D: res[r[CONJ[conj]["id"]]]["decisao"], O: res[r[CONJ[conj]["id"]]]["observacao"]} if r[CONJ[conj]["id"]] in res else dict(r) for r in linhas]
    novo = serializar(bruto, campos, novas); validar(conj, bruto, campos, linhas, novo)
    pasta, v = CONJ[conj]["entrada"].parent, 1
    while (pasta / CONJ[conj]["saida"].format(v)).exists(): v += 1
    dest = pasta / CONJ[conj]["saida"].format(v)
    with open(dest, "xb") as f: f.write(novo)
    cont = {d: sum(x["decisao"] == d for x in res.values()) for d in DECISOES}
    ls = [l for l in livro.linhas if l["conjunto"] == conj]
    resumo = {"data": agora(), "conjunto": conj, "saida": str(dest.relative_to(AQUI)), "sha256_saida": sha(novo), "sha256_entrada": sha(bruto), "sha256_yaml": sha(YAML.read_bytes()),
              "sha256_prompt": sha((PROMPTS / CONJ[conj]["prompt"]).read_bytes()), "modelo": a.modelo, "effort": a.effort, "sdk": sorted({l["sdk"] for l in ls}),
              "contagem": cont, "excluidos_por_duplicata": sum(x["codigo_exclusao"] == "duplicata" for x in res.values()), "pendentes_selados": len(linhas) - len(res),
              "trechos_descartados": sum("trecho_descartado" in x for x in res.values()), "chamadas": len(ls), "chamadas_com_falha": sum(not l["ok"] for l in ls),
              "tokens": {k: sum(l["uso"][k] for l in ls) for k in ls[0]["uso"]}, "custo_usd": round(sum(l["custo_usd"] for l in ls), 4)}
    with open(LOGS / f"resumo_{conj}_{dest.stem[-3:]}.json", "x", encoding="utf-8") as f: json.dump(resumo, f, ensure_ascii=False, indent=1)
    print(json.dumps(resumo, ensure_ascii=False, indent=1)); return True


def preparar(conjs, a):
    dados, trab = {}, []
    for c in conjs:
        dados[c] = ler(CONJ[c]["entrada"]); linhas = dados[c][2]
        if len(linhas) != CONJ[c]["n"] or any(r[D].strip() or r[O].strip() for r in linhas): raise Pare(f"entrada {c} fora do esperado (contagem ou campos já preenchidos)")
        trab += [(c, u, parametros(c, u, a)) for u in unidades(c, linhas)]
    return dados, trab


def main(argv=None, cli=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", choices=("verificar", "piloto", "rodar")); ap.add_argument("--conjunto", choices=("A", "B", "AB"), default="AB")
    ap.add_argument("--modelo", default="claude-sonnet-5-5"); ap.add_argument("--effort", choices=("low", "medium", "high"), default="medium")
    ap.add_argument("--teto", type=float, default=5.0); ap.add_argument("--precos", type=float, nargs=3)
    a = ap.parse_args(argv)
    try:
        precos = a.precos or PRECOS.get(a.modelo)
        if not precos: raise Pare(f"sem preço para {a.modelo}: informe --precos")
        if cli is None:
            import anthropic
            cli = anthropic.Anthropic(max_retries=4)
            try: print("acesso ok:", cli.models.retrieve(a.modelo).id)
            except (anthropic.APIError, TypeError) as e: raise Pare(f"sem acesso à API ({type(e).__name__}): defina ANTHROPIC_API_KEY no ambiente, fora do repo")
        if a.comando == "verificar": return 0
        dados, trab = preparar(a.conjunto, a); livro = Livro(precos, a.teto)
        if a.comando == "piloto":
            executar(cli, livro, [w for c in a.conjunto for w in amostra([w for w in trab if w[0] == c], 5)])
            estimar(livro, trab); return 0
        if estimar(livro, trab) > a.teto: raise Pare("a estimativa passa do teto; nada foi rodado. Aumente --teto se quiser seguir")
        executar(cli, livro, trab)
        return 0 if all([montar(c, dados[c], livro, trab, a) for c in a.conjunto]) else 1
    except Pare as e:
        print(f"PARE: {e}", file=sys.stderr); return 2


if __name__ == "__main__": sys.exit(main())
