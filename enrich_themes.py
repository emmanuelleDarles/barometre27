import csv, pathlib, sqlite3, re, sys
import collecte_themes_v2 as v
# Verified templates from the supplied reports. Reject changed layouts.
root=v.ROOT
specs=[('b50a2099','fractures','2026-11','Ipsos','Personnelles',13,3000,2,'2026-10-30','2026-11-03','Parmi les enjeux suivants, quels sont les deux qui vous préoccupent le plus à titre personnel ?', 'Population française de 18 ans et plus', [('Pouvoir d’achat',47),('Sécurité / délinquance',20),('Dette et déficits',20),('Immigration',19),('Environnement',19),('Santé',16),('Inégalités',14),('Retraites',12),('Éducation',7),('Guerre en Ukraine',6),('Terrorisme',6),('Chômage',5),('Guerre au Moyen-Orient',4),('Épidémies',1)]),('bb16c960','elabe','2026-11','Elabe','Priorités d’action',7,1002,3,'2026-11-17','2026-11-18','Parmi les domaines suivants, lesquels devraient être, selon vous, les priorités d’action du prochain président de la République et de son gouvernement ?', 'Résidents de France métropolitaine de 18 ans et plus',[('Pouvoir d’achat',58),('Santé',34),('Sécurité / délinquance',32),('Dette et déficits',31),('Immigration',26),('Éducation',22),('Inégalités',17),('Emploi',15),('Environnement',15),('Retraites',13),('Fiscalité',9),('Logement',9),('Conflits internationaux',8),('Terrorisme',5)])]
def main():
 c=v.connect(); p=root/'sondages.csv'; rows=list(csv.DictReader(p.open()));
 for prefix,serie,wave,inst,typ,page,n,choix,start,end,q,pop,items in specs:
  found=c.execute('select hash,url from documents where hash like ?', (prefix+'%',)).fetchall()
  if len(found)!=1: continue
  h,url=found[0]; text=(root/'rapports'/f'{h}.txt').read_text(); pg=text.split('\f')[page-1]
  if q not in pg: raise ValueError('Question non reconnue '+h)
  rows=[r for r in rows if (r['serie'],r['vague'])!=(serie,wave)]
  for theme,value in items:
   rows.append(dict(serie=serie,vague=wave,institut=inst,type=typ,question=q,choix=choix,population=pop,n=n,theme=theme,valeur=value,source=url+'#page='+str(page),rapport=url,page=page,libelle=theme,terrain_debut=start,terrain_fin=end))
 import io
 b=io.StringIO(); w=csv.DictWriter(b,fieldnames=v.FIELDS);w.writeheader();w.writerows(rows);v.atomic(p,b.getvalue());v.publish()
if __name__=='__main__':main()
