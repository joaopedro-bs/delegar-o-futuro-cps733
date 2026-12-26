#!/usr/bin/env python3
"""Planilha de revisão CEGA do snowballing v02: só os encaminhados (include + manual_review do @3), sem dizer qual é qual.
A prioridade é mecânica e não usa a saída do classificador:
  1 = título ou resumo com termo de prospecção E termo de IA, sendo o de prospecção no título; 2 = os dois termos, prospecção só no resumo; 3 = demais.
  Dentro de cada nível: mais sementes em comum, depois ordem alfabética.
Uso: .venv do pipeline; python levantamento/snowballing_v02_planilha.py <full.jsonl> [<full.jsonl> ...]"""
import csv,json,re,sys,time,hashlib,urllib.request,urllib.parse
from pathlib import Path
from dotenv import dotenv_values
P=Path('levantamento/execucoes/snowballing_v02')
KEY=dotenv_values(Path.home()/'slr-rag-agentic-pipeline/.env').get('OPENALEX_API_KEY')
cand=list(csv.DictReader(open(P/'candidatos_v02.csv')))
tri=[json.loads(l) for a in sys.argv[1:] for l in open(a)]
assert all(t['status']=='ok' for t in tri),'há erro de chamada: repetir antes'
enc={t['abstract_sha256'] for t in tri if t['decision']!='exclude'}
KW=re.compile(r"foresight|horizon scan|weak signal|scenario|delphi|futures|forecast|anticipat|prospect|foreseeing|emerging tech|roadmap|trend|vorausschau|prospectiv|antecipa|emergence|emerging|technolog(?:y|ical) (?:opportunit|convergence)|convergence technolog|innovation monitoring",re.I)
AI=re.compile(r"\bAI\b|artificial intel|language model|\bLLM|GPT|generative|machine learning|text mining|deep learning|neural|\bNLP\b|natural language|topic model|topic discovery|data.driven|big data|data analytics|clustering|link prediction|embedding|semantic|\bmining|machine.learning|aprendizado de m|k(?:ü|ue)nstliche intelligenz|\bKI\b|inteligencia artificial",re.I)
sel=[r for r in cand if r['resumo'] and hashlib.sha256(r['resumo'].strip().encode()).hexdigest() in enc]
assert len(sel)==len(enc),(len(sel),len(enc))
ids=[r['openalex_id'].split('/')[-1] for r in sel];M={}
for i in range(0,len(ids),50):
    u=f"https://api.openalex.org/works?filter=openalex:{'|'.join(ids[i:i+50])}&per-page=50&select=id,authorships,primary_location,keywords,open_access"+(f"&api_key={KEY}" if KEY else '')
    for x in json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"python-urllib research script"}),timeout=60))['results']: M[x['id']]=x
def pr(r):
    a=r['titulo']+' '+r['resumo']
    return 3 if not(KW.search(a) and AI.search(a)) else 1 if KW.search(r['titulo']) else 2
sel.sort(key=lambda r:(pr(r),-len(r['sementes'].split(';')),r['titulo'].lower()))
import difflib
ANT=[(x['ordem'],x['titulo']) for x in csv.DictReader(open('levantamento/execucoes/textos_completos_v02/corpus_consolidado_v06.csv',encoding='utf-8-sig'))]
n=lambda s:re.sub(r'\W+',' ',s.lower()).strip()
def alerta(r):
    a=[o for o,t in ANT if difflib.SequenceMatcher(None,n(r['titulo']),n(t)).ratio()>.75 or n(t)[:40]==n(r['titulo'])[:40]]
    return f"título parecido com a ordem {', '.join(a)} da revisão anterior: conferir se é duplicata" if a else ''
out=[]
for i,r in enumerate(sel,1):
    x=M.get(r['openalex_id'],{});au=[a['author']['display_name'] for a in x.get('authorships',[])]
    lo=x.get('primary_location') or {}
    out.append({'prioridade':pr(r),'ordem':f"E{i:03d}",'titulo':r['titulo'],'ano':r['ano'],'venue':((lo.get('source') or {}).get('display_name') or ''),'autores':'; '.join(au[:6])+(' et al.' if len(au)>6 else ''),'doi':r['doi'],'resumo':r['resumo'],'palavras_chave_openalex_(derivadas,nao_do_autor)':'; '.join(k['display_name'] for k in x.get('keywords',[])[:6]),'tipo_publicacao':r['tipo'],'idioma':r['idioma'],'url_pagina':'https://doi.org/'+r['doi'] if r['doi'] else lo.get('landing_page_url') or r['openalex_id'],'alerta':alerta(r),'DECISAO_JOAO_(incluir/excluir/duvida)':'','OBSERVACAO_JOAO':''})
C=list(out[0]);B=P/'revisao_snowballing_v02_CEGA_v01'
with open(f'{B}.csv','w',newline='',encoding='utf-8-sig') as f: w=csv.DictWriter(f,C);w.writeheader();w.writerows(out)
import collections;print(len(out),collections.Counter(r['prioridade'] for r in out),'palavras no resumo, mediana',sorted(len(r['resumo'].split()) for r in out)[len(out)//2])
