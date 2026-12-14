#!/usr/bin/env python3
import argparse,csv,datetime as dt,fcntl,hashlib,io,json,os,re,sqlite3,subprocess,tempfile,time,unicodedata
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,quote,urlunsplit
from urllib.request import Request,urlopen
BASE=Path(__file__).resolve().parent
ROOT=BASE/'data/thematiques'; ROOT.mkdir(parents=True,exist_ok=True)
SEEDS={'Ipsos':['https://www.ipsos.com/fr-fr','https://www.ipsos.com/fr-fr/ce-qui-preoccupe-les-francais','https://www.ipsos.com/fr-fr/fractures-francaises-2026'],'Elabe':['https://elabe.fr/','https://elabe.fr/programmes-presidentiels/'],'IFOP':['https://www.ifop.com/'],'OpinionWay':['https://www.opinion-way.com/'],'Harris Interactive':['https://harris-interactive.fr/'],'Odoxa':['https://www.odoxa.fr/'],'CSA':['https://csa.eu/'],'Verian':['https://www.veriangroup.com/fr/'],'CEVIPOF':['https://www.sciencespo.fr/cevipof/fr/']}
KEY=re.compile(r'preoccup|priorit|pouvoir.d.achat|fractures|opinion|barometre|sondage|enquete|programmes-presidentiels|publications|etudes|actualit',re.I)
FIELDS=['serie','vague','institut','type','question','choix','population','n','theme','valeur','source','rapport','page','libelle','terrain_debut','terrain_fin']
def atomic(p,s):
 p.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=p.parent,delete=False) as f: f.write(s); name=f.name
 os.chmod(name,0o644);os.replace(name,p)
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='a' and a.get('href'):self.links.append(a['href'])
def host(u):return (urlsplit(u).hostname or '').removeprefix('www.')
def fetch(u,allowed):
 parts=urlsplit(u);u=urlunsplit((parts.scheme,parts.netloc,quote(parts.path,safe="/%:@!$&'()*+,;=-._~"),quote(parts.query,safe="=&%/:?+,-._~"),""))
 if urlsplit(u).scheme!='https' or host(u) not in allowed:raise ValueError('URL hors périmètre')
 time.sleep(0.7)
 with urlopen(Request(u,headers={'User-Agent':'Barometre27/2.0 public survey research'}),timeout=25) as f:
  if host(f.geturl()) not in allowed:raise ValueError('redirection hors périmètre')
  b=f.read(30_000_001)
  if len(b)>30_000_000:raise ValueError('document trop volumineux')
  return b,f.geturl()
def connect():
 c=sqlite3.connect(ROOT/'collecte.sqlite3');c.execute('pragma journal_mode=WAL');c.executescript('''create table if not exists documents(hash text primary key,institut text,url text,article text,created text);create table if not exists urls(url text primary key,hash text);create table if not exists candidates(id text primary key,hash text,page integer,question text,label text,value real,evidence text);''');return c
def extract(c,h,p):
 result=subprocess.run(['pdftotext','-layout',str(p),'-'],capture_output=True,timeout=90,check=True).stdout.decode('utf8','replace')
 atomic(p.with_suffix('.txt'),result)
 for i,page in enumerate(result.split('\f'),1):
  question=''
  for line in page.splitlines():
   line=line.strip()
   if '?' in line:question=line
   m=re.fullmatch(r'([^\d%]{4,150}?)\s{2,}(\d{1,3}(?:[,.]\d+)?)\s*%',line)
   if not m:continue
   value=float(m[2].replace(',','.'))
   if not 0<=value<=100:continue
   label=m[1].strip();key=hashlib.sha256(f'{h}|{i}|{question}|{label}|{value}'.encode()).hexdigest()
   c.execute('insert or ignore into candidates values(?,?,?,?,?,?,?)',(key,h,i,question,label,value,line))
 c.commit()
def discover(c,budget):
 errors=[]
 c.execute("create table if not exists visits(institut text,url text,stamp real,ok integer,primary key(institut,url))")
 c.execute("create table if not exists frontier(institut text,url text,depth integer,article text,primary key(institut,url))")
 for institute,seeds in SEEDS.items():
  allowed={host(u) for u in seeds};queue=list(c.execute("select url,depth,article from frontier where institut=? order by rowid",(institute,)));queue.extend((u,0,u) for u in seeds);seen=set()
  def priority(item):
   u,d,_=item; p=norm(urlsplit(u).path)
   return (0 if p.endswith(".pdf") or "/fichier-pdf/" in p else 1 if re.search(r"preoccup|priorit|achat|emploi|retraite|sante|immigration|securite|fractures|economie",p) else 2 if d==0 else 3,d)
  queue.sort(key=priority)
  print(institute, "file",len(queue),flush=True)
  attempts=0
  while queue and attempts<budget:
   u,depth,article=queue.pop(0)
   if u in seen:continue
   seen.add(u)
   prior=c.execute("select stamp,ok from visits where institut=? and url=?",(institute,u)).fetchone()
   if prior and time.time()-prior[0] < (86400*7 if prior[1] else 86400):continue
   if c.execute("select 1 from urls where url=?",(u,)).fetchone():
    c.execute("delete from frontier where institut=? and url=?",(institute,u));continue
   attempts+=1
   try:
    b,final=fetch(u,allowed)
    if b.startswith(b'%PDF-'):
     h=hashlib.sha256(b).hexdigest();p=ROOT/'rapports'/f'{h}.pdf';p.parent.mkdir(exist_ok=True)
     if not p.exists():p.write_bytes(b)
     c.execute('insert or ignore into documents values(?,?,?,?,?)',(h,institute,final,article,dt.datetime.now(dt.timezone.utc).isoformat()));c.execute('insert or replace into urls values(?,?)',(u,h));c.commit()
     if not p.with_suffix('.txt').exists():extract(c,h,p)
    elif depth<6:
     parser=Links();parser.feed(b.decode('utf8','replace'))
     found=[]
     for link in parser.links:
      v=urljoin(final,link).split('#')[0];path=urlsplit(v).path
      if host(v)!=host(final) or urlsplit(v).scheme!='https' or v in seen:continue
      if re.search(r'\.(jpg|png|webp|svg|zip|css|js)$|share|login|contact',path,re.I):continue
      pdf=path.lower().endswith('.pdf') or '/fichier-pdf/' in path
      if pdf or KEY.search(norm(path)):found.append((not pdf,v,depth+1,final))
     new=[(v,d,a) for _,v,d,a in sorted(set(found))]
     c.executemany("insert or ignore into frontier values(?,?,?,?)",((institute,v,d,a) for v,d,a in new));c.commit()
     queued={x[0] for x in queue};queue.extend(x for x in new if x[0] not in queued);queue.sort(key=priority)
    c.execute("delete from frontier where institut=? and url=?",(institute,u));c.commit()
    c.execute("insert or replace into visits values(?,?,?,1)",(institute,u,time.time()));c.commit()
   except Exception as e:
    c.execute("insert or replace into visits values(?,?,?,0)",(institute,u,time.time()));c.execute("insert or ignore into frontier values(?,?,?,?)",(institute,u,depth,article));c.commit();errors.append({'institut':institute,'url':u,'error':str(e)})
  c.executemany("insert or ignore into frontier values(?,?,?,?)",((institute,u,d,a) for u,d,a in queue if u not in seen));c.commit()
 atomic(ROOT/'collecte_status.json',json.dumps({'date':dt.datetime.now(dt.timezone.utc).isoformat(),'errors':errors,'documents':c.execute('select count(*) from documents').fetchone()[0],'candidates':c.execute('select count(*) from candidates').fetchone()[0]},ensure_ascii=False,indent=2))
def export(c):
 c.row_factory=sqlite3.Row
 rows=[dict(r) for r in c.execute('select candidates.*,documents.institut,documents.url,documents.article from candidates join documents using(hash)')]
 atomic(ROOT/'a_verifier.json',json.dumps(rows,ensure_ascii=False,indent=2))
def publish():
 rows=[];seen=set()
 for filename in ['sondages.csv','valides.csv','automatiques.csv']:
  p=ROOT/filename
  if not p.exists():continue
  with p.open(encoding='utf8',newline='') as f:
   for r in csv.DictReader(f):
    r={k:r.get(k,'') for k in FIELDS};r['valeur']=float(r['valeur']);dt.date.fromisoformat(r['vague']+'-01')
    if not 0<=r['valeur']<=100 or not r['source'].startswith('https://') or not all(r[k] for k in ['serie','question','theme','population','institut','type']):raise ValueError(r)
    for k in ['n','choix']:r[k]=int(r[k]) if r[k] else None
    if filename!='sondages.csv' and (not all(r[k] for k in ['rapport','page','libelle','terrain_debut','terrain_fin','n']) or dt.date.fromisoformat(r['terrain_debut'])>dt.date.fromisoformat(r['terrain_fin'])):raise ValueError('Métadonnées incomplètes')
    key=(r['serie'],r['vague'],r['theme'])
    if key in seen:
     if filename=='automatiques.csv':continue
     raise ValueError(f'Doublon {key}')
    seen.add(key);rows.append(r)
 out=BASE/'site/data';buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
 atomic(out/'themes.csv',buf.getvalue());atomic(out/'themes.json',json.dumps({'publication':dt.datetime.now(dt.timezone.utc).isoformat(),'observations':rows},ensure_ascii=False))
def main():
 a=argparse.ArgumentParser();a.add_argument('--discover',action='store_true');a.add_argument('--budget',type=int,default=20);args=a.parse_args()
 with (ROOT/'collecte.lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  with connect() as c:
   if args.discover:discover(c,args.budget)
   export(c)
   import auto
   auto.main();publish()
if __name__=='__main__':main()
