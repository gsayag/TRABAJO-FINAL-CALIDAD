"""Versioned final-intervention report. Never overwrite earlier measurement states."""
from pathlib import Path
import csv
import json
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parent.parent
out = root / 'SonarQube_Fase_04/12_Optimizacion_Final'

def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def measures(state):
    data = load(out / 'antes' / state / 'overall_measures.json')
    return {m['metric']: m['value'] for m in data['component']['measures']}

def tests(folder):
    result = dict(tests=0, failures=0, errors=0, skipped=0)
    for path in folder.rglob('TEST-*.xml'):
        suite = ET.parse(path).getroot()
        for key in result:
            result[key] += int(suite.get(key, 0))
    return result

def write_csv(name, fields, rows):
    with (out / name).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

baseline = measures('baseline')
previous = measures('improved_anterior')
coverage = load(out / 'cobertura/coverage_summary.json')
unit = tests(root / 'app/build/test-results/testDebugUnitTest')
android = tests(root / 'app/build/outputs/androidTest-results')
assert unit['tests'] == 40 and not any(unit[k] for k in ['failures', 'errors', 'skipped']), unit
assert android['tests'] > 0, 'Instrumented results missing'
lint = ET.parse(root / 'app/build/reports/lint-results-debug.xml').getroot()
errors = sum(i.get('severity') in ['Error', 'Fatal'] for i in lint.findall('issue'))
warnings = sum(i.get('severity') == 'Warning' for i in lint.findall('issue'))
rows = []

def row(label, before, first, final, evidence, target='No definida'):
    variation = ''
    try:
        variation = round(float(final) - float(first), 4)
    except (TypeError, ValueError):
        pass
    rows.append(dict(Indicador=label, Original=before, Mejorada_anterior=first,
                     Optimizada_final=final, Variacion_absoluta_vs_anterior=variation,
                     Meta=target, Evidencia=evidence))

remote = [
    ('Sonar cobertura general (%)', 'coverage'), ('Sonar cobertura lineas (%)', 'line_coverage'),
    ('Sonar cobertura condiciones (%)', 'branch_coverage'),
    ('Sonar duplicacion (%)', 'duplicated_lines_density'), ('Sonar lineas de codigo', 'ncloc'),
    ('Sonar seguridad MQR (1=A,4=D)', 'software_quality_security_rating'),
    ('Sonar hallazgos seguridad MQR', 'software_quality_security_issues'),
    ('Sonar fiabilidad MQR', 'software_quality_reliability_rating'),
    ('Sonar hallazgos fiabilidad MQR', 'software_quality_reliability_issues'),
    ('Sonar mantenibilidad MQR', 'software_quality_maintainability_rating'),
    ('Sonar hallazgos mantenibilidad MQR', 'software_quality_maintainability_issues'),
    ('Sonar Security Hotspots', 'security_hotspots'), ('Sonar complejidad ciclomática', 'complexity'),
    ('Sonar complejidad cognitiva', 'cognitive_complexity'), ('Sonar deuda tecnica (min)', 'sqale_index')]
for label, key in remote:
    row(label, baseline.get(key, 'NO MEDIDO'), previous.get(key, 'NO MEDIDO'), 'PENDIENTE ANALISIS',
        'antes/*/overall_measures.json', 'Duplicacion <=3%; seguridad A' if key in ['duplicated_lines_density', 'software_quality_security_rating'] else 'No definida')
row('Quality Gate', 'Passed (OK)', 'Passed (OK)', 'PENDIENTE ANALISIS', 'antes/*/quality_gate_status.json')
row('Pruebas unitarias ejecutadas', 1, 34, unit['tests'], 'reportes/test-results/testDebugUnitTest')
row('Pruebas unitarias aprobadas', 1, 34, unit['tests'] - unit['failures'] - unit['errors'] - unit['skipped'], 'reportes/test-results/testDebugUnitTest', 'Todas')
row('Pruebas unitarias fallidas', 0, 0, unit['failures'] + unit['errors'], 'reportes/test-results/testDebugUnitTest', '0')
row('Pruebas instrumentadas ejecutadas', 1, 22, android['tests'], 'instrumentadas_final.txt; reportes/outputs/androidTest-results')
row('Pruebas instrumentadas fallidas', 0, 0, android['failures'] + android['errors'], 'reportes/outputs/androidTest-results', '0')
row('Errores Lint', 0, 0, errors, 'reportes/reports/lint-results-debug.xml', '0')
row('Advertencias Lint', 13, 5, warnings, 'reportes/reports/lint-results-debug.xml')
for label, counter, old in [('JaCoCo lineas general (%)', 'LINE', 12.0586),
                            ('JaCoCo ramas general (%)', 'BRANCH', 37.5),
                            ('JaCoCo instrucciones general (%)', 'INSTRUCTION', 12.1847)]:
    row(label, 0, old, coverage['counters'][counter]['percent'], 'cobertura/coverage_summary.json')
row('JaCoCo lineas logica critica (%)', 0, 97.9021, coverage['critical']['LINE']['percent'],
    'cobertura/coverage_summary.json; misma politica domain+data+model', '>=80% (CUMPLE solo este alcance)')
write_csv('COMPARATIVA_SONARQUBE_FUGA.csv', list(rows[0]), rows)
for name, measured in [('METRICAS_BASELINE_FUGA.csv', baseline), ('METRICAS_IMPROVED_FUGA.csv', previous)]:
    exported = [dict(Metrica=key, Valor=value, Estado='MEDIDO',
                     Version='Original' if measured is baseline else 'Mejorada anterior',
                     Evidencia='antes/*/overall_measures.json') for key, value in measured.items()]
    if measured is previous:
        exported += [dict(Metrica=key, Valor='', Estado='PENDIENTE ANALISIS',
                          Version='Optimizada final', Evidencia='analisis_remoto pendiente') for _, key in remote]
    write_csv(name, list(exported[0]), exported)
gates = []
for state in ['baseline', 'improved_anterior']:
    gate = load(out / 'antes' / state / 'quality_gate_status.json')['projectStatus']
    gates.append(dict(Version=state, Estado=gate['status'], Condiciones_evaluadas=len(gate['conditions']),
                      Alcance='New Code; no acredita metas Overall', Evidencia=f'antes/{state}/quality_gate_status.json'))
gates.append(dict(Version='Optimizada final', Estado='PENDIENTE ANALISIS', Condiciones_evaluadas='',
                  Alcance='NO MEDIDO', Evidencia='analisis_remoto pendiente'))
write_csv('QUALITY_GATE_FUGA.csv', list(gates[0]), gates)

coverage_rows = []
for scope, counters in [('General unitaria', coverage['counters']), ('Critica estructural', coverage['critical'])]:
    for metric, values in counters.items():
        coverage_rows.append(dict(Alcance=scope, Contador=metric, Cubiertos=values['covered'],
                                  No_cubiertos=values['missed'], Total=values['total'], Porcentaje=values['percent']))
write_csv('COBERTURA_FUGA.csv', list(coverage_rows[0]), coverage_rows)
cases = []
for scope, folder in [('Unitaria', root / 'app/build/test-results/testDebugUnitTest'),
                      ('Instrumentada', root / 'app/build/outputs/androidTest-results')]:
    for path in folder.rglob('TEST-*.xml'):
        for case in ET.parse(path).getroot().iter('testcase'):
            state = 'FALLIDO' if case.find('failure') is not None or case.find('error') is not None else 'OMITIDO' if case.find('skipped') is not None else 'APROBADO'
            cases.append(dict(Tipo=scope, Clase=case.get('classname'), Prueba=case.get('name'),
                              Estado=state, Segundos=case.get('time'), Evidencia=str(path.relative_to(root))))
write_csv('RESULTADOS_PRUEBAS_FUGA.csv', list(cases[0]), cases)
findings = [
    dict(Regla='kotlin:S6474', Archivo='gradle/verification-metadata.xml', Antes='Ausente; impacto seguridad LOW',
         Cambio='643 SHA-256; verificacion estricta', Estado='Aplicado; cierre Sonar pendiente', Limitacion='Bootstrap no acredita autenticidad independiente'),
    dict(Regla='kotlin:S7204', Archivo='app/build.gradle.kts', Antes='HIGH; DSL moderno con alcance solo bibliotecas',
         Cambio='R8 completo con isMinifyEnabled/isShrinkResources explicitos; release compilado', Estado='Aplicado; cierre Sonar pendiente', Limitacion='Calificacion A no medida; runtime release no probado'),
    dict(Regla='xml:S5332', Archivo='app/src/main/AndroidManifest.xml', Antes='LOW; politica cleartext no explicita',
         Cambio='usesCleartextTraffic=false', Estado='Aplicado; cierre Sonar pendiente', Limitacion='Aplicacion local sin permiso INTERNET; endurecimiento preventivo')]
write_csv('HALLAZGOS_SONARQUBE_FUGA.csv', list(findings[0]), findings)
trace = [dict(Identificador=f['Regla'], Cambio=f['Cambio'], Verificacion=f['Estado'],
              Evidencia='verificacion_configuracion.json; release_dsl_verificacion.txt; r8_release_evidencia.zip',
              ISO='Seguridad; mantenibilidad') for f in findings]
trace += [dict(Identificador='P07/P08/RF02/RF03/RF06', Cambio='6 pruebas significativas adicionales',
               Verificacion=f"{unit['tests']} unitarias ejecutadas", Evidencia='RESULTADOS_PRUEBAS_FUGA.csv',
               ISO='Adecuacion funcional; fiabilidad'),
          dict(Identificador='REF-UI', Cambio='ScreenHeading y TransactionListPanel compartidos; calculo categorias extraido',
               Verificacion=f"{android['tests']} instrumentadas; consultar resultados", Evidencia='cambios_intervencion.patch; instrumentadas_final.txt',
               ISO='Mantenibilidad; capacidad de interaccion')]
write_csv('TRAZABILIDAD_CORRECCIONES_FUGA.csv', list(trace[0]), trace)

table = '\n'.join('| ' + ' | '.join(str(r[k]) for k in ['Indicador', 'Original', 'Mejorada_anterior', 'Optimizada_final']) + ' |' for r in rows)
report = f'''# Informe de optimización final FUGA

## 1. Objetivo y versiones

Última mejora controlada antes de GitHub Actions. Rama quality/fuga-improvements, HEAD 24c185e con cambios sin commit. Original y mejorada anterior se recuperaron de exportaciones reales exitosas. La primera mejorada de esta comparación corresponde al análisis Prompt03 con 34 tests, no al snapshot Prompt02 de 19 tests. No se modificó FUGA_BASELINE, main ni la configuración de SonarScanner que resuelve la indexación duplicada. El hash de build.gradle.kts se conserva en antes/sonar_config_sha256.txt y se comprueba en verificacion_configuracion.json. No hubo commits, push, merge, exclusiones funcionales ni pipeline.

## 2. Seguridad

Se recuperaron las tres incidencias de issues_all.json y sus reglas. La instancia utiliza MQR (sonar.multi-quality-mode.enabled=true). El rating de seguridad MQR anterior es D=4; el rating legacy tiene otro valor y no se mezcla. Las incidencias son riesgos de configuración clasificados por Sonar; no equivalen a explotación demostrada ni a hotspots (0 en las mediciones anteriores).

- S6474: faltaba gradle/verification-metadata.xml. Se generaron 643 checksums SHA-256 para 392 componentes, sin hashes débiles ni excepciones trust. Se verificó con --dependency-verification strict. Se mantienen las versiones; no se confunde bootstrap desde caché/repositorios con una auditoría independiente de autenticidad o PGP. Revisar cambios de metadata en futuras dependencias.
- S7204: ya existía optimization.enable=true con DSL AGP moderno; la lista packageScope limitaba la optimización a bibliotecas y omitía el paquete aplicativo. Se habilitó R8 completo usando el DSL alternativo oficialmente soportado (isMinifyEnabled=true e isShrinkResources=true más reglas Android por defecto), explícito para el analizador. El mapping demuestra renombrado de clases del aplicativo. No se suprimió ni se marcó la regla como falso positivo. R8 no cifra datos y la actividad de entrada puede conservar su nombre. La compilación release y los artefactos no equivalen a prueba funcional de runtime release.
- S5332: usesCleartextTraffic=false explícito. El target moderno ya restringe cleartext por defecto; la aplicación no solicita INTERNET y no se demostró una fuga. Se endurece la política sin añadir comunicaciones.

Se aplicaron las medidas; no se afirma cierre remoto ni seguridad A sin nuevo análisis.

## 3. Cobertura y pruebas

{unit['tests']} pruebas unitarias, {unit['failures']} fallidas, {unit['errors']} errores, {unit['skipped']} omitidas. Las seis nuevas comprueban distribución 40/60, combinación de categorías, búsqueda y orden estable, desbordamiento y formato de saldo extremo, fechas inválidas y límites de descripción, y 40 escrituras concurrentes desde dos repositorios sin pérdida ni IDs duplicados. Patrón Arrange-Act-Assert y datos sintéticos aislados. Se conservan las pruebas anteriores sin reducir aserciones ni timeouts. No se inventa RED/GREEN para estas ampliaciones.

Se extrajo exactamente el cálculo de categorías ya existente a Finance.categoryBreakdown y se reutiliza desde Compose; no se cambian reglas de negocio. La cobertura general de líneas es {coverage['counters']['LINE']['covered']}/{coverage['counters']['LINE']['total']} = {coverage['counters']['LINE']['percent']} %. La vista crítica estructural es {coverage['critical']['LINE']['covered']}/{coverage['critical']['LINE']['total']} = {coverage['critical']['LINE']['percent']} %. Incluye domain, data y model completos; no se excluyeron pantallas del total. Original con negocio en UI tiene limitación de comparabilidad para esta vista estructural.

Los paquetes críticos superan 80 %, pero el aplicativo completo sigue con cobertura baja. La extracción de componentes reduce el denominador general (1161 a {coverage['counters']['LINE']['total']}); el número de líneas cubiertas aumenta de 140 a {coverage['counters']['LINE']['covered']}. Ambos efectos se declaran. La medición es unitaria; no se fusiona la instrumentada.

## 4. Duplicación y presentación

Se identificaron por inspección encabezados con la misma tipografía/espaciado en tres pantallas y paneles de movimientos repetidos en Dashboard/History. Se extrajeron ScreenHeading y TransactionListPanel conservando textos, dimensiones, estado vacío y callbacks de eliminación. Se reutilizó Finance.history para el orden de recientes. No se rediseñó la interfaz.

Los JSON anteriores tienen densidad/bloques agregados, no rangos de duplications/show. La API sin token devuelve 401; no se atribuyen rangos inventados a Sonar. quality/exportar-duplicacion.ps1 permite recuperarlos desde la sesión autenticada. Reducción a <=3 %: pendiente medición remota; la inspección no permite certificar ese porcentaje. La regresión instrumentada verifica comportamiento, no equivalencia visual píxel a píxel ni usabilidad con personas.

## 5. Ejecuciones

Compilación, 40 unitarias, Lint y cobertura: verificacion_final.txt; validación final del DSL release: release_dsl_verificacion.txt. Instrumentación: {android['tests']} ejecutadas, {android['failures']} fallidas, {android['errors']} errores, {android['skipped']} omitidas; consultar instrumentadas_final.txt y XML originales. Android Lint: {errors} errores y {warnings} advertencias. No se actualizan dependencias para ocultar avisos. Se conserva también el intento bloqueado por acceso a C:/.gradle y la repetición autorizada. Tiempos de Gradle con cachés no son benchmarks.

El cierre definitivo de compilación release/debug, pruebas, Lint y cobertura está en cierre_local.txt; la ejecución instrumentada definitiva está en instrumentadas_cierre.txt. El primer intento instrumentado ejecutó 22 tests con 3 fallos (una aserción de texto y dos timeouts Espresso). Se detectó y corrigió corrupción de caracteres en textos introducida al extraer componentes desde PowerShell; verificacion_textos_originales.json comprueba que todos los literales anteriores se conservan. El segundo intento ejecutó 22 con 1 timeout de restauración; se preservan los XML/HTML de ambos, sin ocultarlos tras el reporte final. No se modificaron pruebas existentes ni sus límites. Para la ejecución final por CLI se usa testOptions.animationsDisabled=true, opción oficial de AGP que no modifica las animaciones del producto ni afecta ejecuciones desde Android Studio. No se prueba con ello una causa raíz de los bloqueos ni su eliminación definitiva. La primera ejecución coincidió con una compilación release; el cierre se ejecuta sin otra compilación concurrente.

## 6. Comparación cuantitativa

| Indicador | Original | Mejorada anterior | Optimizada final |
|---|---|---|---|
{table}

CSV de comparación: variaciones finales solo con valores medidos, puntos porcentuales para porcentajes. No se usa 0 para una medición remota pendiente. No se confunde incremento de cantidad de pruebas con incremento proporcional de alcance funcional.

## 7. SonarQube y Quality Gate

Las exportaciones reales confirman original coverage=0.0 y duplicación=6.4; mejorada coverage=16.9 y duplicación=5.9. En la mejorada, line_coverage=12.1, 140 líneas cubiertas/1161, 102 condiciones cubiertas/272. La cobertura combinada es (140+102)/(1161+272)=16.9 % redondeado: no es el porcentaje de líneas JaCoCo. Los contadores coinciden con el XML preservado y acreditan importación coherente.

Quality Gate anterior OK/Passed en ambos proyectos; respuesta conditions=[]; gate asignado Sonar way con condiciones de New Code. No equivale a aprobación de metas Overall Code, 80 % de cobertura general ni seguridad A. No se alteraron umbrales o configuraciones globales. En esta sesión no hay SONAR_TOKEN y el token de otra PowerShell no se hereda. No se extrajeron credenciales ni se realizó nuevo análisis. Gate y métricas finales remotas quedan PENDIENTES, no Passed heredado.

## 8. Reproducción pendiente

En la PowerShell donde ya está SONAR_TOKEN:

```powershell
.\\quality\\exportar-duplicacion.ps1
.\\quality\\analizar-improved.ps1 -OutputRoot .\\SonarQube_Fase_04\\12_Optimizacion_Final\\analisis_remoto
```

El script detiene errores, conserva reportes, identifica fuentes por hash y verifica Compute Engine y Quality Gate. Analiza únicamente fuga-improved. No ejecutar analizar-baseline ni editar el worktree original. Una vez disponibles los JSON finales, actualizar la comparación con ese análisis y sus identificadores; no usar métricas remotas de la versión anterior como si fueran finales. Capturas reales: CAPTURAS_PENDIENTES.md.

## 9. Riesgos, trazabilidad y CI/CD

Cobertura UI general baja, runtime release pendiente, verificación de autenticidad de dependencias adicional pendiente, duplicación y seguridad A por confirmar en servidor. No hay evidencia de ejecución integral en API26, diferentes tamaños o usuarios. Mantener revisión de datos corruptos/errores de disco, sin almacenar información real. ISO/IEC 25010:2023: adecuación funcional (cálculos), fiabilidad (integridad/concurrencia), seguridad (configuración), mantenibilidad (reuso/pruebas) y capacidad de interacción (regresión de flujos). No es certificación ni cumplimiento íntegro de rúbrica.

Propuestas de Issues y commits locales en PROPUESTAS_ISSUES_COMMITS.md, sin números ficticios. CI/CD queda preparada con comandos y metadatos de verificación; no se implementó GitHub Actions. La futura automatización requiere secretos del repositorio, análisis autenticado y comprobación de metas externas.

## 10. Evidencias y referencias

Directorio versionado de esta intervención: SonarQube_Fase_04/12_Optimizacion_Final. Se conservan las evidencias previas sin sobrescribirlas. CSV, XML/HTML, logs, JSON crudos, diff, mapping R8 y manifiesto SHA-256. Consultar ubicacion_entrega.txt para la copia externa.

- https://docs.gradle.org/current/userguide/dependency_verification.html
- https://developer.android.com/topic/performance/app-optimization/enable-app-optimization
- https://developer.android.com/topic/performance/app-optimization/optimize-specified-packages
- https://developer.android.com/reference/tools/gradle-api/9.0/com/android/build/api/dsl/TestOptions
- Referencias internas: antes/*/issues_all.json, overall_measures.json, quality_gate_status.json y gate_conditions.json; configuración y reportes reales de esta intervención.
'''
(out / 'INFORME_OPTIMIZACION_FINAL_FUGA.md').write_text(report, encoding='utf-8')
(out / 'resumen_resultados.json').write_text(json.dumps(dict(unit=unit, instrumented=android,
    lintErrors=errors, lintWarnings=warnings, coverage=coverage), indent=2), encoding='utf-8')
print('Versioned report and CSV generated from actual local/API evidence.')
