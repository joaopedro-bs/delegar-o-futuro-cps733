#!/usr/bin/env python3
"""Snowballing ampliado (opção E, 26/12/2026): junta os vizinhos de 1 rodada (referências e citantes no OpenAlex)
das 52 obras do corpus, das 2 sementes da rodada v01 e das 2 obras da família Mühlroth, e monta a lista de candidatos.

Uso (raiz da disciplina, .venv do pipeline): python levantamento/snowballing_v02_candidatos.py <cache.jsonl> [--contar]
O cache é o da coleta (dimensionar_snowballing_coleta_v01.py). A chave do OpenAlex vem do .env do pipeline, só em memória.
"""
import csv,json,os,re,sys,time,collections,html,urllib.request,urllib.error,urllib.parse
from pathlib import Path
from dotenv import dotenv_values
csv.field_size_limit(10**7)
PIPE=Path.home()/'slr-rag-agentic-pipeline'
KEY=dotenv_values(PIPE/'.env').get('OPENALEX_API_KEY')
API="https://api.openalex.org/works";SEL="id,doi,title,publication_year,abstract_inverted_index,cited_by_count,referenced_works,type,language"
CF=sys.argv[1];CACHE=dict(json.loads(l) for l in open(CF))
def get(u):
    if u in CACHE: return CACHE[u]
    for i in range(5):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u+(f"&api_key={KEY}" if KEY else ''),headers={"User-Agent":"python-urllib research script"}),timeout=60));break
        except urllib.error.HTTPError as e:
            if e.code==404: r=None;break
            print('HTTP',e.code,u[:90]);err=e.code
            if e.code in(401,403): raise SystemExit('OpenAlex recusou')
            time.sleep(3*(i+1))
    else: raise SystemExit(f'falha {err}')
    CACHE[u]=r;open(CF,'a').write(json.dumps([u,r])+'\n');time.sleep(.12);return r
norm=lambda s:re.sub(r"\W+","",re.sub('<[^>]+>','',html.unescape(s or '')).lower())
rd=lambda p:list(csv.DictReader(open(p,encoding='utf-8-sig')))
lim=lambda d:(d or '').lower().replace('https://doi.org/','')
def resumo(x):
    inv=x.get('abstract_inverted_index') or {}
    return ' '.join(w for _,w in sorted((i,w) for w,ps in inv.items() for i in ps))
def seed(doi,titulo):
    r=get(f"{API}/doi:{urllib.parse.quote(doi)}?select={SEL}") if doi else None
    if not r:
        q=re.sub(r'[^\w\s]',' ',re.sub('<[^>]+>','',titulo))
        for c in (get(f"{API}?filter=title.search:{urllib.parse.quote(q)}&per-page=5&select={SEL}") or {}).get('results',[]):
            if norm(c['title'])==norm(titulo): return c
    return r
O=Path('outputs/insumos_artigo_v06');ext=rd(O/'extracao_52_v03.csv')
seeds={'S1':('10.1016/j.futures.2026.103883',''),'S2':('10.1111/puar.70048','')}
seeds.update({r['ordem']:(r['doi'],r['titulo']) for r in ext})
seeds.update(M20=('10.1109/tem.2020.2989214',''),M23=('10.1007/s11192-023-04672-y',''))
# já vistos: runs finais da busca, os 265 mais AUD045 e os 105 da rodada v01 que tinham resumo
R=PIPE/'.pipeline-runs';D,T=set(),set()
for l in open('levantamento/runs_finais_v01.txt'):
    if l.strip():
        for a in json.load(open(R/f'{l.strip()}.json'))['articles']: D.add(lim(a['doi']));T.add(norm(a['title']))
for r in rd('levantamento/execucoes/textos_completos_v02/corpus_consolidado_v06.csv'): D.add(lim(r['doi']));T.add(norm(r['titulo']))
v1=rd('outputs/insumos_artigo_v01/snowballing_v01.csv');V1=set()
for r in v1:
    if r['resumo'].strip(): D.add(lim(r['doi']));T.add(norm(r['titulo']));V1.add(r['openalex_id'])
for d,t in seeds.values(): D.add(lim(d));T.add(norm(t))
D.discard('');T.discard('')
C={};info=[]
def add(x,k,dr):
    c=C.setdefault(x['id'],dict(x=x,sem=set(),dir=set()));c['sem'].add(k);c['dir'].add(dr)
for k,(d,t) in seeds.items():
    w=seed(d,t)
    if not w: info.append(dict(semente=k,openalex='não encontrada',referencias='',citantes='',citantes_coletados=''));continue
    ids=[i.split('/')[-1] for i in w['referenced_works']]
    for i in range(0,len(ids),50):
        for x in get(f"{API}?filter=openalex:{'|'.join(ids[i:i+50])}&per-page=50&select={SEL}")['results']: add(x,k,'referencia')
    cur,n='*',0
    while cur:
        g=get(f"{API}?filter=cites:{w['id'].split('/')[-1]}&per-page=100&cursor={cur}&select={SEL}")
        for x in g['results']: add(x,k,'citante');n+=1
        cur=g['meta'].get('next_cursor') if g['results'] and n<g['meta']['count'] else None
    info.append(dict(semente=k,openalex=w['id'],referencias=len(ids),citantes=w['cited_by_count'],citantes_coletados=n))
GR={i['semente'] for i in info if i['citantes'] not in('',None) and int(i['citantes'] or 0)>100}
f=collections.Counter();vist={};out=[]
for i,c in sorted(C.items(),key=lambda z:(-len(z[1]['sem']),z[0])):
    x=c['x'];doi,t=lim(x['doi']),norm(x['title']);f['unicos']+=1
    if doi in D or (t and t in T) or i in V1: f['ja_vistos']+=1;continue
    if (x['publication_year'] or 0)<2020: f['antes_2020']+=1;continue
    if not t: f['sem_titulo']+=1;continue
    if t in vist: f['repetido_titulo']+=1;vist[t]['sementes']=';'.join(sorted(set(vist[t]['sementes'].split(';'))|c['sem']));continue
    so_gr=c['dir']=={'citante'} and c['sem']<=GR
    ab=resumo(x)
    r=dict(openalex_id=i,doi=doi,titulo=re.sub('<[^>]+>','',html.unescape(x['title'])),ano=x['publication_year'],tipo=x['type'],idioma=x.get('language') or '',sementes=';'.join(sorted(c['sem'])),direcao=';'.join(sorted(c['dir'])),so_citante_de_obra_muito_citada=so_gr,fonte_resumo='openalex' if len(ab)>=80 else '',resumo=ab if len(ab)>=80 else '')
    vist[t]=r;out.append(r)
print(dict(f),'candidatos',len(out));print('muito citadas',GR)
for g in(False,True):
    o=[r for r in out if r['so_citante_de_obra_muito_citada']==g];print('só citante de muito citada' if g else 'demais',len(o),'com resumo',sum(bool(r['resumo']) for r in o))
print('só citante, por semente',collections.Counter(r['sementes'] for r in out if r['so_citante_de_obra_muito_citada'] and r['resumo']).most_common(6))
P=Path('levantamento/execucoes/snowballing_v02')
for nome,linhas in(('candidatos_v01.csv',out),('sementes_v01.csv',info)):
    with open(P/nome,'w',newline='',encoding='utf-8') as h: w=csv.DictWriter(h,linhas[0].keys());w.writeheader();w.writerows(linhas)
json.dump(dict(f),open(P/'funil_coleta_v01.json','w'))
