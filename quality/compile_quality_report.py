from pathlib import Path
import csv,json,xml.etree.ElementTree as ET,hashlib,subprocess,re
B=Path('SonarQube_Fase_04')
FINAL=B/'09_Improved_Final/reevaluacion_notificaciones/reportes'
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def csvout(p,rows):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def junit(folder):
    cases=[]
    for p in folder.rglob('TEST-*.xml'):
        for c in ET.parse(p).findall('.//testcase'):
            bad=c.find('failure') is not None or c.find('error') is not None
            cases.append({'name':c.get('name'),'class':c.get('classname'),'time':float(c.get('time',0)),'state':'FALLIDO' if bad else ('OMITIDO' if c.find('skipped') is not None else 'APROBADO'),'evidence':p.as_posix()})
    return {'executed':len(cases),'passed':sum(c['state']=='APROBADO' for c in cases),'failed':sum(c['state']=='FALLIDO' for c in cases),'skipped':sum(c['state']=='OMITIDO' for c in cases),'cases':cases}
def lint(p):
    issues=ET.parse(p).findall('issue')
    return {'errors':sum(i.get('severity') in ['Error','Fatal'] for i in issues),'warnings':sum(i.get('severity')=='Warning' for i in issues),'issues':issues}
basecov=load(B/'05_JaCoCo/baseline/coverage_summary.json')
p2cov=load(B/'05_JaCoCo/improved_prompt02/coverage_summary.json')
p3cov=load(B/'05_JaCoCo/improved_prompt03_final/coverage_summary.json')
bu=junit(B/'03_Baseline/reportes/test-results/testDebugUnitTest')
bai=junit(B/'03_Baseline/preservacion_completa/outputs/androidTest-results')
p2u=junit(B/'04_Improved_Inicial/reportes/test-results/testDebugUnitTest')
p2ai=junit(Path('Fase_04/06_Pruebas_Instrumentadas/cierre_validado/resultados'))
fu=junit(FINAL/'test-results/testDebugUnitTest');fai=junit(FINAL/'outputs/androidTest-results')
bl=lint(Path('evaluacion_inicial_Fase_03/04_Android_Lint/lint-results-debug.xml'))
p2l=lint(B/'04_Improved_Inicial/reportes/reports/lint-results-debug.xml')
fl=lint(FINAL/'reports/lint-results-debug.xml')
assert (bu['executed'],p2u['executed'],fu['executed'],fai['executed'])==(1,19,34,22)
assert not any(x['failed'] or x['skipped'] for x in [bu,bai,p2u,p2ai,fu,fai])
stages=[('baseline',basecov,bu,bai,bl,'fuga-baseline'),('prompt02',p2cov,p2u,p2ai,p2l,'fuga-improved'),('prompt03',p3cov,fu,fai,fl,'fuga-improved')]
metrics={}
for stage,cov,unit,android,li,key in stages:
    rows=[]
    def add(metric,value,tool,scope,unitLabel,evidence,note='',target=''):
        rows.append({'Estado_version':stage,'Project_key':key,'Indicador':metric,'Valor':value if value is not None else '', 'Unidad':unitLabel,'Herramienta':tool,'Alcance':scope,'Estado':'MEDIDO' if value is not None else 'NO MEDIDO','Meta':target,'Evidencia':evidence,'Nota':note})
    for name,field in [('Unitarias ejecutadas','executed'),('Unitarias aprobadas','passed'),('Unitarias fallidas','failed'),('Unitarias omitidas','skipped')]:add(name,unit[field],'JUnit XML','unitarias','casos','reportes JUnit de '+stage,'Alcance diferente entre versiones')
    for name,field in [('Instrumentadas ejecutadas','executed'),('Instrumentadas aprobadas','passed'),('Instrumentadas fallidas','failed'),('Instrumentadas omitidas','skipped')]:add(name,android[field],'JUnit Android XML','instrumentadas','casos','reportes Android de '+stage,'Prompt02 reutiliza reporte preservado; final aisla notificacion nativa sin retirar aserciones')
    for counter,name in [('LINE','Cobertura JaCoCo lineas general'),('BRANCH','Cobertura JaCoCo ramas general'),('INSTRUCTION','Cobertura JaCoCo instrucciones general')]:
        c=cov['counters'][counter];add(name,c['percent'],'JaCoCo','todo el codigo de produccion','%',cov['xml'],f"{c['covered']}/{c['total']}; solo unitarias")
    c=cov['critical']['LINE'];add('Cobertura JaCoCo critica estructural',c['percent'],'JaCoCo','domain/data/model completos','%',cov['xml'],f"{c['covered']}/{c['total']}; original tiene negocio embebido en UI; no equivalencia funcional completa",'>=80')
    for field,name in [('covered','Lineas JaCoCo cubiertas'),('missed','Lineas JaCoCo sin cubrir'),('total','Lineas JaCoCo ejecutables')]:add(name,cov['counters']['LINE'][field],'JaCoCo','produccion','lineas',cov['xml'])
    add('Clases con instrucciones cubiertas',cov['counters']['CLASS']['covered'],'JaCoCo','produccion','clases',cov['xml'],'Una instruccion cubierta no significa clase completa')
    add('Clases sin instrucciones cubiertas',cov['counters']['CLASS']['missed'],'JaCoCo','produccion','clases',cov['xml'])
    add('Errores Android Lint',li['errors'],'Android Lint','debug','avisos','Lint XML de '+stage)
    add('Advertencias Android Lint',li['warnings'],'Android Lint','debug','avisos','Lint XML de '+stage)
    add('Defectos locales corregidos',{'baseline':0,'prompt02':8,'prompt03':9}[stage],'Registro local','DEF-001 a DEF-009','defectos','fichas y regresiones','No son issues Sonar; TST-NOTIFY no se cuenta como defecto financiero')
    add('Defectos altos locales abiertos',3 if stage=='baseline' else 0,'Registro local','catalogo identificado, no auditoria global','defectos','fichas y regresiones')
    add('Regresiones con RED/GREEN documentado',{'baseline':0,'prompt02':3,'prompt03':4}[stage],'JUnit y evidencia RED','casos identificados','casos','RED/GREEN de fase 02 y DEF009','Original no contiene tests nuevos de regresion; no se agregaron para su cobertura')
    sonar=[('Lineas de codigo Sonar','ncloc'),('Cobertura general Sonar','coverage'),('Cobertura de lineas Sonar','line_coverage'),('Cobertura condiciones Sonar','branch_coverage'),('Lineas sin cubrir Sonar','uncovered_lines'),('Problemas fiabilidad Sonar','segun modo'),('Rating fiabilidad Sonar','segun modo'),('Problemas seguridad Sonar','segun modo'),('Vulnerabilidades Sonar','solo Standard si disponible'),('Rating seguridad Sonar','segun modo'),('Problemas mantenibilidad Sonar','segun modo'),('Rating mantenibilidad Sonar','segun modo'),('Security Hotspots Sonar','security_hotspots'),('Hotspots revisados Sonar','security_hotspots_reviewed'),('Duplicacion Sonar','duplicated_lines_density'),('Complejidad ciclomatica Sonar','complexity'),('Complejidad cognitiva Sonar','cognitive_complexity'),('Deuda tecnica Sonar','segun modo'),('Quality Gate Sonar','alert_status')]
    goals={'Rating mantenibilidad Sonar':'A','Duplicacion Sonar':'<=3 %','Vulnerabilidades Sonar':'0 confirmadas abiertas, requiere triage; no equivale a hotspots','Quality Gate Sonar':'Condiciones asignadas reales, no modificadas'}
    for name,keyMetric in sonar:add(name,None,'SonarQube Web API','Overall Code','segun metrica','01_Entorno: HTTP 401 / token ausente','Sin envio autenticado; clave prevista: '+keyMetric,goals.get(name,''))
    metrics[stage]=rows
csvout(B/'METRICAS_BASELINE_FUGA.csv',metrics['baseline'])
csvout(B/'METRICAS_IMPROVED_FUGA.csv',metrics['prompt02']+metrics['prompt03'])
comp=[]
for index,base in enumerate(metrics['baseline']):
    p2=metrics['prompt02'][index];p3=metrics['prompt03'][index]
    a=base['Valor'];v=p3['Valor'];middle=p2['Valor']
    numeric=base['Estado']=='MEDIDO' and p3['Estado']=='MEDIDO' and isinstance(a,(int,float)) and isinstance(v,(int,float))
    absolute=round(v-a,4) if numeric else '';delta02=round(v-middle,4) if numeric else ''
    relative=round((v-a)*100/a,4) if numeric and a!=0 and base['Unidad']!='%' else ''
    state='REGISTRADO' if numeric else 'NO MEDIDO'
    if base['Indicador']=='Cobertura JaCoCo critica estructural':state='CUMPLE EN VISTA ESTRUCTURAL DECLARADA' if v>=80 else 'NO CUMPLE'
    comp.append({'Indicador':base['Indicador'],'Valor_original':a,'Valor_prompt02':middle,'Valor_prompt03':v,'Variacion_absoluta_final_vs_original':absolute,'Unidad_variacion':'puntos porcentuales' if base['Unidad']=='%' else base['Unidad'],'Variacion_porcentual_final_vs_original':relative,'Variacion_final_vs_prompt02':delta02,'Meta':base['Meta'],'Estado':state,'Evidencia':base['Evidencia']+'; '+p3['Evidencia'],'Nota':base['Nota']+(' Sin variacion relativa con base cero o no medida.' if relative=='' else '')})
csvout(B/'COMPARATIVA_SONARQUBE_FUGA.csv',comp)
coverage=[]
for stage,cov,*_ in stages:
    for scope,source in [('general_unitaria',cov['counters']),('critica_estructural_unitaria',cov['critical'])]:
        for counter,v in source.items():coverage.append({'Estado_version':stage,'Alcance':scope,'Contador':counter,'Cubierto':v['covered'],'Sin_cubrir':v['missed'],'Denominador':v['total'],'Porcentaje':v['percent'] if v['percent'] is not None else '', 'Estado':'MEDIDO' if v['total'] else 'NO EVALUABLE','XML':cov['xml']})
csvout(B/'COBERTURA_FUGA.csv',coverage)
qg=[]
for stage,*_,key in stages:
    for scope in ['Overall Code','New Code']:qg.append({'Estado_version':stage,'Proyecto':key,'Gate_asignado':'NO MEDIDO','Alcance':scope,'Estado_gate':'NO MEDIDO','Condiciones':'NO CONSULTABLES SIN TOKEN','Incumplidas':'NO MEDIDO','No_evaluables':'NO MEDIDO','Definicion_New_Code':'predeterminada declarada por usuario, no verificada','Evidencia':'01_Entorno/api_qualitygates_list.json','Nota':'No inferir gate de Gradle/JaCoCo; no se modifico servidor'})
csvout(B/'QUALITY_GATE_FUGA.csv',qg)
csvout(B/'HALLAZGOS_SONARQUBE_FUGA.csv',[{'Origen':'SonarQube API','Estado':'NO MEDIDO','Proyecto':'fuga-baseline / fuga-improved','Regla':'','Archivo':'','Linea':'','Severidad':'NO MEDIDA','Descripcion':'Sin SONAR_TOKEN; proyectos/gate HTTP 401. No hay incidencias Sonar verificadas ni conteo cero.','Evidencia':'01_Entorno; guardia de credencial','Correccion':'Pendiente scripts autenticados'}])
trace=[
 {'ID':'CFG-JACOCO','Requisito':'RNF06/P17','Origen':'Politica previa','Archivo':'app/build.gradle.kts','Cambio':'JaCoCo nativo debug 0.8.16, XML/HTML sin exclusiones funcionales','Prueba':'1/19/34 unitarias segun version','Antes':'Sin medicion','Despues':'Tres reportes validos; critica final 140/143','Evidencia':'05_JaCoCo; COBERTURA_FUGA.csv','ISO':'Mantenibilidad'},
 {'ID':'CFG-SONAR','Requisito':'RNF06/P17','Origen':'Solicitud de analisis','Archivo':'build.gradle.kts; quality/','Cambio':'Plugin 7.6.0.18749 y destinos explicitos, credencial de entorno','Prueba':'Configuracion/resolver y guardia sin token','Antes':'Sin configuracion','Despues':'Preparado; analisis autenticado bloqueado','Evidencia':'02_Configuracion; API401','ISO':'Mantenibilidad'},
 {'ID':'DEF-009','Requisito':'RF06/P11','Origen':'Inspeccion + Android Lint ApplySharedPref, no Sonar','Archivo':'data/TransactionStorage.kt','Cambio':'Comprobar segundo commit y diferenciar fallo de recuperacion','Prueba':'PersistenceUnitTest.DEF009_failedRollbackIsExplicitlyReportedAsRecoveryFailure','Antes':'RED 34 casos, 1 fallo','Despues':'GREEN 34 aprobados, misma asercion','Evidencia':'08_Correcciones/RED_reportes; GREEN_reportes; cierre','ISO':'Fiabilidad; interaccion'},
 {'ID':'TEST-PERSIST','Requisito':'RF01/RF02/RF03/RF06','Origen':'Huecos JaCoCo','Archivo':'PersistenceUnitTest.kt; libs.versions.toml','Cambio':'15 tests JVM relevantes; JSON-java solo testImplementation','Prueba':'Persistencia, JSON, limites, fallos y totales','Antes':'19 unitarias; critica 42/140','Despues':'34 unitarias; critica 140/143','Evidencia':'05_JaCoCo; JUnit XML','ISO':'Adecuacion funcional; fiabilidad'},
 {'ID':'TST-NOTIFY','Requisito':'RNF05/RNF06','Origen':'Timeout Espresso, no importe incorrecto observado','Archivo':'MainActivity.kt; AppFlowTest.kt','Cambio':'Notificacion inyectable, Toast normal conservado','Prueba':'23 aserciones previas y 3 nuevas de mensajes','Antes':'21/22, 1 timeout','Despues':'22/22 con notificacion aislada','Evidencia':'09_Improved_Final; verificacion_aserciones_UI.json','ISO':'Mantenibilidad; fiabilidad de pruebas'}]
csvout(B/'TRAZABILIDAD_CORRECCIONES_FUGA.csv',trace)
caseRows=[]
for stage,unit,android in [('baseline',bu,bai),('prompt02',p2u,p2ai),('prompt03',fu,fai),('prompt03_intento_timeout',{'cases':[]},junit(B/'09_Improved_Final/reportes/outputs/androidTest-results')),('red_DEF009',junit(B/'08_Correcciones/RED_reportes/test-results/testDebugUnitTest'),{'cases':[]})]:
    for typ,result in [('unit',unit),('android',android)]:
        for c in result['cases']:caseRows.append({'Estado_version':stage,'Tipo':typ,**c})
csvout(B/'10_Comparacion/RESULTADOS_EJECUCIONES.csv',caseRows)
lintrows=[]
for i in fl['issues']:
    loc=i.find('location');lintrows.append({'Regla':i.get('id'),'Severidad':i.get('severity'),'Archivo':loc.get('file') if loc is not None else '', 'Linea':loc.get('line') if loc is not None else '', 'Descripcion':i.get('message'),'Estado':'Pendiente justificado; no suprimido'})
if lintrows:csvout(B/'07_Hallazgos/LINT_FINAL.csv',lintrows)
identity=load(B/'09_Improved_Final/source_identity.json')['sourceTreeSha256']
p2identity=load(B/'04_Improved_Inicial/source_identity.json')['sourceTreeSha256']
summary={}
for stage,cov,u,ai,li,_ in stages:summary[stage]={'unit':u['executed'],'android':ai['executed'],'line':cov['counters']['LINE'],'critical':cov['critical']['LINE'],'lintErrors':li['errors'],'lintWarnings':li['warnings']}
summary.update(sonar='NO MEDIDO: sin credencial ni analisis autenticado',sourceTreeSha256=identity)
(B/'10_Comparacion/resumen_final.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
selected=['Unitarias ejecutadas','Unitarias aprobadas','Unitarias fallidas','Instrumentadas ejecutadas','Instrumentadas aprobadas','Instrumentadas fallidas','Cobertura JaCoCo lineas general','Cobertura JaCoCo ramas general','Cobertura JaCoCo instrucciones general','Cobertura JaCoCo critica estructural','Errores Android Lint','Advertencias Android Lint','Defectos locales corregidos','Cobertura general Sonar','Problemas fiabilidad Sonar','Problemas seguridad Sonar','Problemas mantenibilidad Sonar','Security Hotspots Sonar','Duplicacion Sonar','Deuda tecnica Sonar','Quality Gate Sonar']
def display(v):return f'{v:.4f}' if isinstance(v,float) else (str(v) if v!='' else 'NO MEDIDO')
comparisonTable='| Indicador | Original | PROMPT 02 | PROMPT 03 | Delta final/original |\n|---|---:|---:|---:|---:|\n'+'\n'.join('| '+' | '.join([c['Indicador'],display(c['Valor_original']),display(c['Valor_prompt02']),display(c['Valor_prompt03']),display(c['Variacion_absoluta_final_vs_original'])+(' pp' if c['Unidad_variacion']=='puntos porcentuales' and c['Variacion_absoluta_final_vs_original']!='' else '')])+' |' for c in comp if c['Indicador'] in selected)
coverageTable='| Version | Lineas | Ramas | Instrucciones | Lineas criticas estructurales |\n|---|---:|---:|---:|---:|\n'
for stage,cov,*_ in stages:
    vals=[cov['counters']['LINE'],cov['counters']['BRANCH'],cov['counters']['INSTRUCTION'],cov['critical']['LINE']]
    coverageTable+='| '+stage+' | '+' | '.join(f"{x['covered']}/{x['total']} ({x['percent']:.4f} %)" for x in vals)+' |\n'
context={'IDENTITY':identity,'P2_IDENTITY':p2identity,'COMPARISON_TABLE':comparisonTable,'COVERAGE_TABLE':coverageTable,'GENERAL_FINAL':f"{p3cov['counters']['LINE']['percent']:.4f}",'CRITICAL_FINAL':f"{p3cov['critical']['LINE']['percent']:.4f}",'DELTA_GENERAL_P2':f"{p3cov['counters']['LINE']['percent']-p2cov['counters']['LINE']['percent']:.4f}",'DELTA_CRITICAL_P2':f"{p3cov['critical']['LINE']['percent']-p2cov['critical']['LINE']['percent']:.4f}"}
template=(B/'11_Informe/informe.template.md').read_text(encoding='utf-8-sig')
for k,v in context.items():template=template.replace('{{'+k+'}}',v)
assert '{{' not in template
(B/'11_Informe/INFORME_SONARQUBE_JACOCO_FUGA.md').write_text(template,encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False))
