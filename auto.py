import collecte_themes_v2 as v
import re,csv,io,json,datetime as dt
MONTHS='janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre'.split()
Q='Parmi les enjeux suivants, quels sont les trois qui vous préoccupent le plus à titre personnel ?'
LABELS=[('pouvoir d.achat','Pouvoir d’achat'),('systeme social','Système social (santé et retraites)'),('immigration','Immigration'),('delinquance','Sécurité / délinquance'),('protection de l.environnement','Environnement'),('inegalites sociales','Inégalités'),('crises internationales','Conflits internationaux'),('systeme scolaire','Éducation'),('menace terroriste','Terrorisme'),('dette et des deficits','Dette et déficits'),('taux de chomage','Chômage'),('risques d.epidemies','Épidémies')]
def parse(text,url):
 pages=text.split('\f'); cover=v.norm(pages[0]);
 if not re.search(r'barometre\s+(?:politique\s+)?ipsos\s*-\s*la tribune',cover):return None
 m=re.search(r'\b('+'|'.join(MONTHS)+r')\s+(20\d\d)\b',cover)
 if not m:return None
 month=MONTHS.index(m[1])+1;year=int(m[2]);meta=[]
 for pg in pages:
  s=v.norm(pg)
  if not re.search(r'echantillons?\s+dates? de terrain',s):continue
  if not re.search(r'population\s+francaise|population francaise',s) or not re.search(r'18\s+(?:ans|\s*ans)',s):continue
  a=re.search(r'\b(\d{1,2}[ .]?\d{3}) personnes,\s+du (\d{1,2}) au (\d{1,2}) ('+'|'.join(MONTHS)+r') (20\d\d)',s)
  if a and MONTHS.index(a[4])+1==month and int(a[5])==year:meta.append((int(re.sub(r'\D','',a[1])),int(a[2]),int(a[3])))
 if len(set(meta))!=1:return None
 n,d1,d2=meta[0]; start=dt.date(year,month,d1);end=dt.date(year,month,d2)
 if not 100<=n<=100000 or start>end:return None
 matches=[]
 for i,pg in enumerate(pages,1):
  if Q not in pg or not re.search(r'(?:a tous|à tous)',pg,re.I):continue
  if re.search(r'proximite partisane|symp\.|details',v.norm(pg)):continue
  found={}
  for line in pg.splitlines():
   a=re.fullmatch(r'\s*(.*?)\s{2,}(\d{1,3})(?:\s{2,}\d{1,3})?\s*',line)
   if not a:continue
   hits=[t for pat,t in LABELS if re.search(pat,v.norm(a[1]))]
   if len(hits)!=1:continue
   if hits[0] in found:break
   found[hits[0]]=(a[1].strip(),int(a[2]))
  else:
   if len(found)==12 and all(0<=x[1]<=100 for x in found.values()) and 270<=sum(x[1] for x in found.values())<=306:matches.append((i,found))
 if len(matches)!=1:return None
 i,found=matches[0]
 return [dict(serie='ipsos-tribune-3',vague=f'{year}-{month:02}',institut='Ipsos',type='Personnelles',question=Q,choix=3,population='Population française de 18 ans et plus',n=n,theme=t,valeur=x[1],source=url+'#page='+str(i),rapport=url,page=i,libelle=x[0],terrain_debut=str(start),terrain_fin=str(end)) for t,x in found.items()]
def main():
 c=v.connect(); rows=[];audit=[];groups={}
 for h,inst,url,article,created in c.execute('select * from documents'):
  p=v.ROOT/'rapports'/f'{h}.txt'
  if not p.exists():continue
  try:r=parse(p.read_text(),url) if inst=='Ipsos' else None
  except (ValueError,UnicodeError):r=None
  audit.append(dict(hash=h,status='recognized' if r else 'review_required'))
  if r:groups.setdefault(r[0]['vague'],[]).append(r)
 for wave,items in groups.items():
  if len(items)==1:rows.extend(items[0])
 b=io.StringIO();w=csv.DictWriter(b,fieldnames=v.FIELDS);w.writeheader();w.writerows(rows);v.atomic(v.ROOT/'automatiques.csv',b.getvalue());v.atomic(v.ROOT/'extraction_audit.json',json.dumps(audit,ensure_ascii=False));print('Mesures automatiques:',len(rows),flush=True)
if __name__=='__main__':main()
