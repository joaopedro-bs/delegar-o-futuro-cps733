"""Apoio ao rodar.sh (CPS733, levantamento). Dois comandos:

  total  BASE QUERY ANO_INICIAL   -> imprime o total disponível na base antes do teto
  log    ARQUIVO_SAIDA BASE STRING_ID QUERY_ID QUERY TETO TOTAL PIPELINE_DIR LOG_CSV
                                  -> extrai o resumo do run e acrescenta uma linha ao log

Só usa a biblioteca padrão + PyYAML (já no .venv do pipeline). Nunca imprime chaves.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

UA = {"User-Agent": "cps733-levantamento (mailto:pipeline)", "Accept": "application/json"}


def _get(url: str, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def total(base: str, query: str, year_from: int) -> str:
    try:
        if base == "openalex":
            p = {"search": query, "filter": f"from_publication_date:{year_from}-01-01", "per-page": 1}
            if os.environ.get("OPENALEX_API_KEY"):
                p["api_key"] = os.environ["OPENALEX_API_KEY"]
            return str(_get("https://api.openalex.org/works?" + urllib.parse.urlencode(p))["meta"]["count"])
        if base == "semantic_scholar":
            h = {"x-api-key": os.environ["SEMANTIC_SCHOLAR_API_KEY"]} if os.environ.get("SEMANTIC_SCHOLAR_API_KEY") else {}
            p = {"query": query, "year": f"{year_from}-", "limit": 1, "fields": "title"}
            for attempt in range(4):
                try:
                    return str(_get("https://api.semanticscholar.org/graph/v1/paper/search?" + urllib.parse.urlencode(p), h)["total"])
                except urllib.error.HTTPError as e:
                    if e.code != 429:
                        raise
                    import time
                    time.sleep(2 + 2 * attempt)
            return "erro_429"
        if base == "crossref":
            p = {"query": query, "filter": f"from-pub-date:{year_from}-01-01", "rows": 0}
            return str(_get("https://api.crossref.org/works?" + urllib.parse.urlencode(p))["message"]["total-results"])
        if base == "doaj":
            return str(_get("https://doaj.org/api/search/articles/" + urllib.parse.quote(query, safe="") + "?pageSize=1")["total"])
        if base == "core":
            h = {"Authorization": "Bearer " + os.environ.get("CORE_API_KEY", "")}
            return str(_get("https://api.core.ac.uk/v3/search/works?" + urllib.parse.urlencode({"q": query, "limit": 1}), h)["totalHits"])
        if base == "openaire":
            p = {"search": query, "type": "publication", "pageSize": 1, "fromPublicationDate": f"{year_from}-01-01"}
            return str(_get("https://api.openaire.eu/graph/v3/research-products?" + urllib.parse.urlencode(p))["header"]["numFound"])
        return "nao_disponivel"
    except Exception as exc:  # o total é informativo; não pode travar a rodada
        return f"erro:{type(exc).__name__}"


def _summary(output_path: str) -> dict:
    text = open(output_path, encoding="utf-8", errors="replace").read()
    blocks = re.findall(r"^\{\n.*?^\}$", text, flags=re.S | re.M)
    for block in reversed(blocks):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        if "run_id" in data and "counts" in data:
            return data
    return {}


def log(output_path, base, string_id, query_id, query, teto, total_disp, pipeline_dir, log_csv):
    s = _summary(output_path)
    c = s.get("counts", {})
    try:
        import yaml
        cfg = yaml.safe_load(open(os.path.join(pipeline_dir, "config/llm_config.yaml")))
        modelo = cfg["llm_profiles"]["high_accuracy_eval"]["model"]
    except Exception:
        modelo = "nao_lido"
    commit = subprocess.run(["git", "-C", pipeline_dir, "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    row = {
        "data_hora_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "base": base, "string_id": string_id, "query_id": query_id, "sintaxe_executada": query,
        "filtro_ano": "2020-", "teto": teto, "total_disponivel": total_disp,
        "encontrados": c.get("found", ""), "filtrados_ano": c.get("publication_year_filtered", ""),
        "avaliados": c.get("evaluated", ""), "incluidos": c.get("included", ""),
        "excluidos": c.get("excluded", ""), "manual_review": c.get("manual_review", ""),
        "falhas": c.get("failures", ""), "baixados": c.get("downloaded", ""),
        "run_id": s.get("run_id", ""), "status": s.get("status", "sem_resumo_do_run"),
        "perfil": "cps733_delegacao@1", "modelo_triagem": modelo, "commit_pipeline": commit,
    }
    new = not os.path.exists(log_csv)
    with open(log_csv, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    print(f"[log] {base} {query_id}: run={row['run_id'] or '-'} status={row['status']} "
          f"total={total_disp} encontrados={row['encontrados']} incl={row['incluidos']} "
          f"excl={row['excluidos']} manual={row['manual_review']} falhas={row['falhas']}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "total":
        print(total(sys.argv[2], sys.argv[3], int(sys.argv[4])))
    elif cmd == "log":
        log(*sys.argv[2:11])
    else:
        sys.exit("uso: total|log")
