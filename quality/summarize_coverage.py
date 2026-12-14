from pathlib import Path
import xml.etree.ElementTree as ET,json,csv,sys
xml=Path(sys.argv[1]);out=Path(sys.argv[2]);stage=sys.argv[3];out.mkdir(parents=True,exist_ok=True)
r=ET.parse(xml).getroot()
def counters(node):
 result={}
 for c in node.findall('counter'):
  covered=int(c.get('covered'));missed=int(c.get('missed'));total=covered+missed
  result[c.get('type')]={'covered':covered,'missed':missed,'total':total,'percent':round(100*covered/total,4) if total else None}
 return result
summary={'stage':stage,'scope':'Unit tests only; all production project classes','xml':str(xml),'counters':counters(r),'criticalPolicy':'domain + data + model packages; structural view, not whole financial role in baseline','critical':{}}
assert summary['counters']['INSTRUCTION']['total']>0,'No valid denominator: NO MEDIDO'
critical=[p for p in r.findall('package') if p.get('name') in ['com/example/myapplication/domain','com/example/myapplication/data','com/example/myapplication/model']]
for metric in ['INSTRUCTION','BRANCH','LINE','METHOD','CLASS']:
 covered=sum(counters(p).get(metric,{}).get('covered',0) for p in critical)
 missed=sum(counters(p).get(metric,{}).get('missed',0) for p in critical)
 total=covered+missed
 summary['critical'][metric]={'covered':covered,'missed':missed,'total':total,'percent':round(100*covered/total,4) if total else None}
rows=[]
for p in r.findall('package'):
 rows.append({'stage':stage,'scope':'package','name':p.get('name'),'counters':counters(p)})
 for c in p.findall('class'):rows.append({'stage':stage,'scope':'class','name':c.get('name'),'counters':counters(c)})
with (out/'class_package_coverage.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['stage','scope','name','counter','covered','missed','total','percent']);w.writeheader()
 for row in rows:
  for metric,data in row['counters'].items():w.writerow({k:row[k] for k in ['stage','scope','name']}|{'counter':metric}|data)
(out/'coverage_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
