#!/usr/bin/env python3
"""Recupera resumos dos candidatos do snowballing v02 com as mesmas regras de aceite de recuperar_resumos.py.
Entra: candidatos_v01.csv. Sai: candidatos_v02.csv (só a trilha triável; resumo e fonte preenchidos quando achados).
Rodar com o .venv do pipeline. Sem e-mail de contato nas requisições."""
import asyncio,csv,collections,json,os,sys
from pathlib import Path
AQ=Path(__file__).resolve().parent;sys.path.insert(0,str(AQ))
for k in('CROSSREF_CONTACT_EMAIL','OPENALEX_CONTACT_EMAIL','UNPAYWALL_EMAIL'): os.environ[k]='anonymous@example.org'
import recuperar_resumos as rr, httpx
from dotenv import load_dotenv
load_dotenv(rr.PIPELINE_DIR/'.env')
P=AQ/'execucoes/snowballing_v02';CA=P/'.cache_resumos.json'
rows=[r for r in csv.DictReader(open(P/'candidatos_v01.csv')) if r['so_citante_de_obra_muito_citada']=='False']
alvo=[r for r in rows if not r['resumo']]
ORD=['openalex_doi','crossref_doi','s2_batch','openalex','openaire','doaj']  # CORE fora: 14 s por consulta e 2 recuperações exclusivas em 314 na rodada de 07/12
C=json.load(open(CA)) if CA.exists() else {}
async def main():
    cl=rr.montar_clientes(['openalex','openaire','doaj'])
    async with httpx.AsyncClient(headers={'User-Agent':'python-httpx','Accept':'application/json'},follow_redirects=True) as h:
        com=[r for r in alvo if r['doi']]
        async def s2():
            hd={'x-api-key':os.environ['SEMANTIC_SCHOLAR_API_KEY']} if os.environ.get('SEMANTIC_SCHOLAR_API_KEY') else {}
            for i in range(0,len(com),100):
                b=com[i:i+100]
                for t in range(6):
                    q=await h.post('https://api.semanticscholar.org/graph/v1/paper/batch',params={'fields':'title,abstract'},json={'ids':['DOI:'+r['doi'] for r in b]},headers=hd,timeout=60)
                    if q.status_code==200: break
                    await asyncio.sleep(5*(t+1))
                else: print('s2 falhou',q.status_code);continue
                for r,x in zip(b,q.json()):
                    ab=rr.limpar_jats((x or {}).get('abstract'));ok=ab and rr.abstract_valido(ab,r['titulo'])
                    C.setdefault(r['openalex_id'],{})['s2_batch']=['hit',ab,rr.sim(x['title'],r['titulo']),'doi'] if ok else ['sem_resumo','',0,'']
        async def um(n):
            for r in alvo:
                c=C.setdefault(r['openalex_id'],{})
                if n in c and not c[n][0].startswith('erro'): continue
                c[n]=list(await rr.consultar(n,r,h,cl));await asyncio.sleep(rr.PAUSA.get(n,.3));json.dump(C,open(CA,'w'),ensure_ascii=False)
        await asyncio.gather(s2(),*(um(n) for n in ORD if n!='s2_batch'))
asyncio.run(main());json.dump(C,open(CA,'w'),ensure_ascii=False)
for r in alvo:
    c=C[r['openalex_id']];n=next((n for n in ORD if c.get(n,[''])[0]=='hit'),None)
    if n: r['resumo'],r['fonte_resumo']=c[n][1],f"{n} ({c[n][3]}, sim {c[n][2]:.2f})"
with open(P/'candidatos_v02.csv','w',newline='',encoding='utf-8') as f: w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
print('alvo',len(alvo),'recuperados',sum(bool(r['resumo']) for r in alvo),'triáveis',sum(bool(r['resumo']) for r in rows),'sem',sum(not r['resumo'] for r in rows))
for n in ORD: print(n,collections.Counter(C[r['openalex_id']].get(n,['-'])[0] for r in alvo))
print(collections.Counter(r['fonte_resumo'].split(' ')[0] for r in alvo))
