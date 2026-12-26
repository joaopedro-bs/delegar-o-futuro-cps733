#!/usr/bin/env python3
"""Triagem de registros EXTERNOS ao banco (ex.: candidatos do snowballing) com um perfil congelado.

Reaproveita, sem alterar o pipeline, o mesmo caminho da carga completa: load_review_profile,
screen_article + decide e o registro de uso (run_paid de scripts/rescreen_profile.py).
Entrada: CSV com colunas doi, titulo, resumo (outras são ignoradas).
Modos: dry-run (padrão; sem modelo, só contagens e estimativa) | full (PAGO; exige --confirm-paid,
--price-in, --price-out, --price-source, --max-cost-usd). Escreve só JSONL em --out-dir; nada no banco.

Rodar da raiz do pipeline, com .venv ativo e .env carregado:
  python levantamento/triar_externos_v01.py \
     --csv <snowballing_v01.csv> --profile cps733_delegacao@3 --out-dir <dir> [--mode full ...]
"""
from __future__ import annotations
import argparse, asyncio, csv, hashlib, json, os, sys
from datetime import datetime, timezone
from pathlib import Path

PIPE = Path(os.environ.get("PIPELINE_DIR", Path.cwd())).resolve()
for p in (PIPE, PIPE / "scripts"):
    sys.path.insert(0, str(p))
import rescreen_profile as rp  # noqa: E402  (só leitura: usa record_key, est_tokens, cost, run_paid)


def args_():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--csv", type=Path, required=True)
    a.add_argument("--profile", default="cps733_delegacao@3")
    a.add_argument("--expected-hash-prefix", default="7563272e", help="aborta se o perfil não for o congelado")
    a.add_argument("--out-dir", type=Path, required=True)
    a.add_argument("--label", default="snowballing_v01")
    a.add_argument("--mode", choices=("dry-run", "full"), default="dry-run")
    a.add_argument("--confirm-paid", action="store_true")
    a.add_argument("--price-in", type=float); a.add_argument("--price-out", type=float)
    a.add_argument("--price-source"); a.add_argument("--max-cost-usd", type=float)
    a.add_argument("--max-calls", type=int, default=None)
    a.add_argument("--concurrency", type=int, default=1)
    a.add_argument("--assumed-output-tokens", type=int, default=250)
    return a.parse_args()


def main():
    args = args_()
    from src.core.review_profiles.loader import load_review_profile
    prof, h = load_review_profile(args.profile)
    if not h.startswith(args.expected_hash_prefix):
        print(f"PARE: hash do perfil {h} não começa por {args.expected_hash_prefix}", file=sys.stderr); return 2
    min_chars = prof.decision_policy.min_abstract_chars
    final, sem = {}, []
    with args.csv.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if (row.get("ja_no_corpus_265") or "").lower() == "true":
                continue  # já triado no corpus das 265
            doi = (row.get("doi") or "").strip().lower() or None
            k = rp.record_key(doi, row.get("titulo"))
            ab = (row.get("resumo") or "").strip()
            if len(ab) < min_chars:
                sem.append(k); continue
            final[k] = {"doi": doi, "title": row.get("titulo") or "", "abstract": ab,
                        "decision": None, "matched_inclusion": None, "matched_exclusion": None, "confidence": None,
                        "abstract_source": "openalex_snowballing", "abstract_chars": len(ab)}
    keys = sorted(final)
    tin = sum(rp.est_tokens(prof, final[k]) for k in keys)
    args.to_profile, args.from_profile, args.selar = args.profile, "externo", False
    est = rp.cost(len(keys), tin, args.assumed_output_tokens, args)
    resumo = {"perfil": args.profile, "hash": h, "min_abstract_chars": min_chars, "triaveis": len(keys),
              "sem_resumo_utilizavel": len(sem), "tokens_entrada_estimados": tin,
              "custo_estimado_usd": None if est is None else round(est, 4), "modo": args.mode,
              "em": datetime.now(timezone.utc).isoformat()}
    print(json.dumps(resumo, ensure_ascii=False))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    tag = args.profile.replace("@", "_v") + "_" + args.label
    (args.out_dir / f"externos_{tag}_{args.mode}_resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2))
    (args.out_dir / f"externos_{tag}_sem_resumo.txt").write_text("\n".join(sem) + "\n")
    if args.mode == "dry-run":
        return 0
    if not (args.confirm_paid and args.price_in is not None and args.price_out is not None
            and args.price_source and args.max_cost_usd is not None):
        print("Modo full exige --confirm-paid, --price-in, --price-out, --price-source e --max-cost-usd.", file=sys.stderr); return 2
    from src.core.llm.config import load_llm_config
    model = load_llm_config("config/llm_config.yaml").llm_profiles["high_accuracy_eval"].model
    out = args.out_dir / f"externos_{tag}_full.jsonl"
    n = asyncio.run(rp.run_paid(keys, final, prof, h, args, out, model))
    print(f"{n} chamada(s) com {model}; resultados em {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
