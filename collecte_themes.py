#!/usr/bin/env python3
"""Import validated survey observations; discover source links for manual review."""
import csv,json, pathlib, datetime, urllib.request, re, html, argparse
BASE=pathlib.Path(__file__).resolve().parent
FIELDS=['serie','vague','institut','type','question','choix','population','n','theme','valeur','source']
def publish():
 p=BASE/'data/thematiques/sondages.csv'; rows=list(csv.DictReader(p.open(encoding='utf-8'))); seen=set()
 for r in rows:
  k=(r['serie'],r['vague'],r['theme']); assert k not in seen,k; seen.add(k)
  r['valeur']=float(r['valeur']); assert 0<=r['valeur']<=100 and r['source'].startswith('https://'); r['choix']=int(r['choix']) if r['choix'] else None; r['n']=int(r['n']) if r['n'] else None
  datetime.date.fromisoformat(r['vague']+'-01')
 out=BASE/'site/data'; out.mkdir(parents=True,exist_ok=True)
 for name,content in [('themes.json',json.dumps({'publication':datetime.datetime.now(datetime.timezone.utc).isoformat(),'observations':rows},ensure_ascii=False)),('themes.csv',p.read_text())]:
  tmp=out/(name+'.tmp'); tmp.write_text(content,encoding='utf-8'); tmp.replace(out/name)
def discover():
 # Public pages only; no automatic extraction or publication of unverified numbers.
 urls=['https://www.ipsos.com/fr-fr/ce-qui-preoccupe-les-francais','https://www.ipsos.com/fr-fr/fractures-francaises-2026','https://elabe.fr/programmes-presidentiels/']
 result=[]
 for url in urls:
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Barometre27 thematic source review'}),timeout=15) as f: body=f.read(2000000).decode('utf-8','replace')
   from urllib.parse import urljoin
   links=sorted({urljoin(url,html.unescape(x)) for x in re.findall(r'href=[\"\']([^\"\']+)[\"\']',body) if re.search(r'\.pdf|preoccup|barometre|fractures|programmes-presidentiels',x,re.I)})
   from urllib.parse import urlparse
   domain = urlparse(url).hostname
   links = [
       link for link in links
       if urlparse(link).hostname == domain
       and (
           urlparse(link).path.lower().endswith('.pdf')
           or '/fichier-pdf/' in urlparse(link).path
       )
   ]
   result.append({'source':url,'links':links})
  except Exception as e: result.append({'source':url,'error':str(e)})
 (BASE/'data/thematiques/a_verifier.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':
 a=argparse.ArgumentParser(); a.add_argument('--discover',action='store_true'); args=a.parse_args(); publish();
 if args.discover: discover()
