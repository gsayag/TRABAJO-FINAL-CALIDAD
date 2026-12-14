from pathlib import Path
import json,csv,sys
r=Path(sys.argv[1]);data=json.loads((r/'overall_measures.json').read_text(encoding='utf-8-sig'))
if 'component' not in data:print('Overall metrics unavailable; not measured.');sys.exit(0)
catfile=r/'metric_catalog.json';cat=json.loads(catfile.read_text(encoding='utf-8-sig')) if catfile.exists() else {}
meta={m['key']:m for m in cat.get('metrics',[])}
rows=[]
for m in data['component'].get('measures',[]):
 info=meta.get(m['metric'],{})
 rows.append({'projectKey':data['component']['key'],'scope':'Overall Code','metric':m['metric'],'rawValue':m.get('value',''),'type':info.get('type',''),'name':info.get('name',''),'state':'MEDIDO' if 'value' in m else 'NO MEDIDO','evidence':'overall_measures.json'})
newfile=r/'new_measures.json'
if newfile.exists():
 new=json.loads(newfile.read_text(encoding='utf-8-sig'))
 for m in new.get('component',{}).get('measures',[]):
  info=meta.get(m['metric'],{});value=m.get('value',m.get('period',{}).get('value',''))
  rows.append({'projectKey':data['component']['key'],'scope':'New Code','metric':m['metric'],'rawValue':value,'type':info.get('type',''),'name':info.get('name',''),'state':'MEDIDO' if value!='' else 'NO MEDIDO','evidence':'new_measures.json'})
if rows:
 with (r/'sonar_metrics.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
gate=json.loads((r/'quality_gate_status.json').read_text(encoding='utf-8-sig'))
ps=gate.get('projectStatus',{});conditions=[]
for c in ps.get('conditions',[]):
 conditions.append({'projectKey':data['component']['key'],'gateStatus':ps.get('status','NO MEDIDO'),'scope':'New Code' if c.get('metricKey','').startswith('new_') else 'Overall Code','metric':c.get('metricKey'),'conditionStatus':c.get('status','NO MEDIDO'),'actualValue':c.get('actualValue','NO EVALUABLE'),'threshold':c.get('errorThreshold',''),'comparator':c.get('comparator',''),'ignoredConditions':ps.get('ignoredConditions','')})
if conditions:
 with (r/'gate_conditions.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(conditions[0]));w.writeheader();w.writerows(conditions)
print('Actual API metrics exported; no Quality Gate result inferred from build status.')
