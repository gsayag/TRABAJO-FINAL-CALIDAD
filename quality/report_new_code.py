from pathlib import Path
import csv
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parent.parent
out = root / 'SonarQube_Fase_04/13_New_Code'
load = lambda path: json.loads(path.read_text(encoding='utf-8-sig'))
lines = load(out / '42_lineas_antes_despues.json')
new = load(out / 'new_coverage_local.json')
combined = load(out / 'combined_summary/coverage_summary.json')
lock = load(root / 'quality/new-code-reference.json')
gate = load(out / 'antes_sonar/quality_gate_status.json')['projectStatus']
assert gate['status'] == 'ERROR'
assert gate['period']['parameter'] == lock['referenceParameter']
assert len(lines) == 42 and new['linesCovered'] == 42 and new['conditionsToCover'] == 14

def tests(folder):
    result = dict(tests=0, failures=0, errors=0, skipped=0)
    for path in folder.rglob('TEST-*.xml'):
        suite = ET.parse(path).getroot()
        for key in result:
            result[key] += int(suite.get(key, 0))
    return result

unit = tests(root / 'app/build/test-results/testDebugUnitTest')
device = tests(root / 'app/build/outputs/androidTest-results')
assert unit == dict(tests=42, failures=0, errors=0, skipped=0), unit
assert device == dict(tests=6, failures=0, errors=0, skipped=0), device
lint = ET.parse(root / 'app/build/reports/lint-results-debug.xml').getroot()
errors = sum(i.get('severity') in ['Error', 'Fatal'] for i in lint.findall('issue'))
warnings = sum(i.get('severity') == 'Warning' for i in lint.findall('issue'))

def csv_file(name, rows):
    with (out / name).open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

rows = []
for row in lines:
    file = row['file'].replace('\\', '/')
    name = file.split('/')[-1]
    number = row['line']
    method = {
        'Finance.kt': 'CategoryStat.<init>' if number == 36 else 'Finance.categoryBreakdown',
        'ScreenSections.kt': 'ScreenHeading' if number < 37 else 'TransactionListPanel / callback',
        'CategoriesScreen.kt': 'CategoriesScreen / remember(categoryBreakdown)',
        'DashboardScreen.kt': 'DashboardScreen / remember(recentTxs)',
        'HistoryScreen.kt': 'HistoryScreen / onDelete callback'
    }[name]
    after = row['after']
    rows.append(dict(Archivo=file, Linea=number, Metodo=method,
                     Instrucciones_cubiertas_antes=row['ci'], Instrucciones_cubiertas_despues=after['ci'],
                     Condiciones_cubiertas_antes=row['cb'], Condiciones_no_cubiertas_antes=row['mb'],
                     Condiciones_cubiertas_despues=after['cb'], Condiciones_no_cubiertas_despues=after['mb'],
                     Pruebas='CategoryRegressionTest; FinancialEdgeCasesTest' if name == 'Finance.kt' else 'NewCodeCoverageTest',
                     Identificacion='Diff referencia preservada + JaCoCo; validacion API sources pendiente'))
csv_file('LINEAS_NUEVAS_FUGA.csv', rows)
comparisons = []
for metric, before, after, origin in [
    ('new_coverage', 16.1, round(new['newCoverageReconstructed'], 4), 'Antes Sonar real; despues reconstruccion local'),
    ('new_line_coverage', round(700 / 42, 4), 100, 'Reconstruccion del conjunto fijo; no valor API final'),
    ('new_branch_coverage', round(200 / 14, 4), round(1300 / 14, 4), 'Reconstruccion del conjunto fijo; no valor API final'),
    ('new_lines_to_cover', 42, 42, '42 declaradas y reconstruidas sin cambiar produccion'),
    ('new_uncovered_lines', 35, 0, 'JaCoCo + diff referencia'),
    ('new_conditions_to_cover', 14, 14, 'JaCoCo + diff referencia'),
    ('new_uncovered_conditions', 12, 1, 'JaCoCo + diff referencia'),
    ('Quality Gate', 'ERROR / Failed', 'PENDIENTE ANALISIS AUTENTICADO', 'antes_sonar/quality_gate_status.json'),
    ('Version analisis', lock['analysisVersion'], lock['analysisVersion'], 'Protegida por script; verificacion remota posterior pendiente'),
    ('Periodo referencia', lock['referenceParameter'], lock['referenceParameter'], 'Sin cambios solicitados al servidor'),
    ('Sonar Overall coverage', 18.3, 'PENDIENTE', 'No mezclar con line coverage ni cobertura local combinada')]:
    comparisons.append(dict(Indicador=metric, Antes=before, Despues=after, Evidencia_y_alcance=origin))
csv_file('COMPARACION_NEW_CODE_FUGA.csv', comparisons)

main = root / 'app/src/main'
previous = root / 'SonarQube_Fase_04/12_Optimizacion_Final/fuentes_finales/app/src/main'
for file in main.rglob('*'):
    if file.is_file():
        assert file.read_bytes() == (previous / file.relative_to(main)).read_bytes(), file
assert (root / 'build.gradle.kts').read_bytes() == (out / 'antes_config/build.gradle.kts').read_bytes()
(out / 'validacion_produccion.json').write_text(json.dumps(dict(mainSourcesUnchanged=True,
    workingSonarBuildConfigurationUnchanged=True, analysisVersion=lock['analysisVersion'],
    reference=gate['period'], sourceIdentityFile='source_identity.json'), indent=2), encoding='utf-8')

report = f'''# Cobertura de New Code de FUGA

## Objetivo y alcance

Superar 80 % sobre el mismo conjunto de New Code, sin desplazar la referencia ni modificar condiciones del Quality Gate. Rama quality/fuga-improvements, HEAD 24c185e, cambios sin commit. No se modificaron FUGA_BASELINE, main ni el código funcional app/src/main. El archivo build.gradle.kts de indexación funcional permanece idéntico. No hay exclusiones nuevas, supresiones ni eliminación de código. No se ejecutó commit, push, merge ni GitHub Actions.

## Referencia recuperada

Análisis anterior: 0c502860-d1f3-44fe-a282-ee56161d377c, 2026-12-14T17:08:11+0000. Versión actual protegida: `{lock['analysisVersion']}`. PREVIOUS_VERSION referencia `{lock['referenceParameter']}`, fecha `{lock['referenceDate']}`. Estado remoto recuperado: Failed, new_coverage=16.1, umbral 80, duplicación nueva 0 y nuevas incidencias 0. Overall coverage=18.3 no equivale a cobertura de líneas. JSON originales preservados en antes_sonar.

## Identificación de las 42 líneas

Se cruzó el snapshot exacto del análisis de referencia con las líneas ejecutables del XML JaCoCo. Se reconstruyen 42 líneas y 14 condiciones. Las 7 líneas cubiertas y 2 condiciones anteriores producen (7+2)/(42+14)*100=16.0714 %, exactamente 16.1 % redondeado como Sonar. LINEAS_NUEVAS_FUGA.csv contiene las 42 líneas, métodos, instrucciones y condiciones antes/después.

| Archivo | Líneas ejecutables nuevas |
|---|---|
| domain/Finance.kt | 36, 41–46 |
| ui/components/ScreenSections.kt | 26–33, 37–49, 51–53 |
| ui/screens/CategoriesScreen.kt | 59, 70–71 |
| ui/screens/DashboardScreen.kt | 69, 78–79, 283 |
| ui/screens/HistoryScreen.kt | 91–92, 142–143 |

La identificación se obtiene de fuentes preservadas y JaCoCo, no de una respuesta API sources autenticada. La consulta real de new_coverage, new_line_coverage, new_branch_coverage, new_lines_to_cover, new_uncovered_lines, new_conditions_to_cover y new_uncovered_conditions respondió HTTP 401. No se atribuyen a la API valores reconstruidos. El exportador de solo lectura exportar-new-code.ps1 permite contrastar cada isNew y sus contadores desde la sesión con token.

## Pruebas implementadas

Dos JUnit: categoría en febrero bisiesto con céntimos, exclusión de marzo/ingresos, desbordamiento y periodo con solo ingresos. Se conservan las 40 anteriores sin cambios. Seis Compose: encabezado con espaciado por defecto/expreso; panel vacío a filas monetarias de solo lectura; eliminación con callback exacto y retorno a vacío; saldo exacto y navegación del dashboard; reparto 40/60 del mes; confirmación/cancelación de eliminación en historial. Datos sintéticos; sin almacenamiento real. Son aserciones de comportamiento, no invocaciones para ejecutar líneas sin comprobar resultados.

Resultados: **42/42 unitarias aprobadas; 6/6 instrumentadas focalizadas aprobadas**, cero fallos, errores u omisiones. La suite instrumentada anterior de 22 no se repitió completa en esta intervención; el timeout histórico queda pendiente de diagnóstico y no se declara solucionado. No se compara la aprobación de 6 pruebas focalizadas con la de toda la suite anterior.

## JaCoCo y resultados

AGP 9.4.1, Gradle 9.6.0, JaCoCo 0.8.16. Se habilita enableAndroidTestCoverage en debug y se mantiene enableUnitTestCoverage. La agregación nativa testAllSuites requiere una versión AGP posterior, por lo que no se actualiza el stack: fugaCombinedDebugCoverage utiliza JacocoReport para combinar el .exec JVM con .ec real del dispositivo, analizando todas las clases de producción Kotlin/Java. No se aplica otro agente a Test. El nuevo clasificador runtime del agente requirió registrar su checksum; el bloqueo de verificación original se preservó y después pasó la verificación estricta. No se añadió una excepción de confianza.

Reporte combinado: app/build/reports/coverage/combined/debug/report.xml y html/index.html. Los reportes unitarios originales permanecen separados. No hay advertencias de incompatibilidad de clases en el log de combinación. Los datos de ejecución se conservan en reportes/outputs.

- Líneas del conjunto nuevo cubiertas: **42/42, 100 %**.
- Condiciones del conjunto nuevo cubiertas: **13/14, 92.8571 %**.
- Cobertura combinada reconstruida del conjunto nuevo: **55/56, 98.2143 %**, superior al objetivo local del 80 %.
- General de líneas combinada de toda la aplicación: **{combined['counters']['LINE']['covered']}/{combined['counters']['LINE']['total']} = {combined['counters']['LINE']['percent']} %**.
- Vista crítica estructural domain/data/model combinada: **{combined['critical']['LINE']['covered']}/{combined['critical']['LINE']['total']} = {combined['critical']['LINE']['percent']} %**.

La rama restante está en ScreenSections.kt:48, llamada segura onDelete?.invoke(item). El callback solo es accesible si onDelete es no nulo. No se excluye ni se cambia código para ocultarla. No se requiere 100 % para cumplir el objetivo de 80 %.

La cobertura general anterior era unitaria; la nueva combinada amplía el alcance a dispositivo. No se presenta ese aumento como crecimiento de cobertura unitaria. La cobertura general Sonar final y su New Code final siguen pendientes de medición remota.

## Verificación y seguridad de la medición

Compilación debug, JUnit completo, Android Lint y generación combinada: BUILD SUCCESSFUL. Lint: {errors} errores y {warnings} advertencias. Compose focalizado: BUILD SUCCESSFUL. Versiones/dependencias permanecen; el checksum adicional corresponde al agente de la misma versión ya seleccionada. Ver logs compilacion_metadata.txt, compose_cobertura.txt y cobertura_combinada.txt. Se preservó el fallo inicial por verificación del runtime antes de registrar la nueva variante del artefacto.

common.ps1 ya no deriva projectVersion del hash que incluye tests. analizar-improved.ps1 acepta AnalysisVersion explícita y por defecto mantiene la actual. Antes de enviar, exige que la versión remota y el periodo coincidan con new-code-reference.json. Después comprueba de nuevo modo, fecha y parámetro, y escribe reference_verification.json. Las pruebas de guardas rechazan fecha o parámetro alterados y periodo ausente. El hash completo de fuentes se conserva exclusivamente como identidad en source_identity.json; no determina el periodo.

El perfil CombinedCoverage aplica un init script de medición que solo cambia la ruta del XML del módulo. No modifica fuentes, tests ni indexación en el build.gradle.kts. verifyFugaCoverageImport confirmó el valor efectivo `:app.sonar.coverage.jacoco.xmlReportPaths` y la versión protegida. Se rechazan reportes instrumentados con fallos; no se combina una ejecución fallida como aprobada. El script exporta las métricas nuevas y termina con error si el gate remoto no es OK, conservando los JSON.

## Quality Gate y limitaciones

Último estado remoto conocido: **Failed**. Esta sesión no hereda SONAR_TOKEN de la PowerShell independiente; consulta API HTTP 401. La aprobación final remota está **PENDIENTE**, no se infiere del 98.21 % local. Las 42 líneas de producción no cambiaron y no se solicitó ninguna actualización del periodo al servidor. La confirmación posterior del mismo periodo requiere ejecutar el análisis autenticado protegido. El script lo comprueba antes/después y se detiene ante discrepancias.

No se acreditan usabilidad humana, todos los dispositivos, reinicio real de proceso o solución del timeout histórico. No se modificaron las reglas del Quality Gate. No se mezclan resultados de Sonar y JaCoCo ni se afirma cumplimiento íntegro de la rúbrica.

## Comandos exactos pendientes

En la PowerShell que ya contiene SONAR_TOKEN, desde el repositorio:

```powershell
.\\quality\\exportar-new-code.ps1
.\\quality\\analizar-improved.ps1 -AnalysisVersion "improved-prompt03-770ff653eab3" -CombinedCoverage -OutputRoot .\\SonarQube_Fase_04\\13_New_Code\\analisis_remoto
.\\quality\\exportar-new-code.ps1
```

El primer comando conserva las líneas remotas anteriores, el segundo importa el XML combinado con la versión fija, el tercero exporta los resultados nuevos. No ejecutar con una versión inventada ni cambiar el periodo manualmente. Conservar reference_verification.json, new_measures.json, quality_gate_status.json y el log JaCoCo XML importer. El gate debe informar OK y la fecha/parámetro deben seguir siendo los registrados arriba; hasta comprobarlo no declarar Passed.

Si fuera necesario recrear datos de cobertura del dispositivo:

```powershell
.\\gradlew.bat :app:connectedDebugAndroidTest "-Pandroid.testInstrumentationRunnerArguments.class=com.example.myapplication.NewCodeCoverageTest"
if ($LASTEXITCODE -ne 0) {{ throw "Pruebas Compose fallidas" }}
.\\gradlew.bat :app:fugaCombinedDebugCoverage
```

Esto ejecuta únicamente las 6 pruebas focalizadas; para toda la suite retirar el filtro y registrar cualquier fallo sin ocultarlo.

## Evidencias y referencias

Directorio de esta intervención: SonarQube_Fase_04/13_New_Code. No se sobrescriben los anteriores. CSV de 42 líneas y comparación; XML/HTML unitario y combinado; .exec/.ec; resultados de las 6 pruebas; snapshots de configuración; guardas y SHA-256. Capturas reales: New Code/Quality Gate después del análisis autenticado, periodo de referencia y ScreenSections.kt en el HTML JaCoCo combinado. Panel local: http://localhost:9000/dashboard?id=fuga-improved.

- https://developer.android.com/studio/test/coverage-report
- https://docs.sonarsource.com/sonarqube-server/analyzing-source-code/scanners/sonarscanner-for-gradle
- Fuentes primarias internas: JSON del análisis 0c502860-d1f3-44fe-a282-ee56161d377c, snapshot f54161c81eab, XML y ejecuciones reales preservados.
'''
(out / 'INFORME_NEW_CODE_FUGA.md').write_text(report, encoding='utf-8')
(out / 'resultados_verificados.json').write_text(json.dumps(dict(unit=unit, compose=device,
    lintErrors=errors, lintWarnings=warnings, newCodeReconstructed=new, finalRemoteQualityGate='PENDIENTE',
    productionUnchanged=True), indent=2), encoding='utf-8')
print('Report and CSV generated; no remote Passed claim.')
