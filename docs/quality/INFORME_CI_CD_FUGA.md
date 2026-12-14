# Informe de integración continua y entrega técnica de FUGA

## 1. Introducción y objetivo

Proyecto académico FUGA, Calidad de Software, Ingeniería de Sistemas, UNSA. Esta intervención prepara integración continua con GitHub Actions para detectar regresiones y producir APK/reportes verificables. No constituye despliegue a Google Play ni demuestra todavía ejecución remota. El workflow se denomina FUGA - Android Quality CI.

## 2. Alcance y versión

Repositorio gsayag/TRABAJO-FINAL-CALIDAD, rama quality/fuga-improvements, HEAD 24c185e. Existen mejoras de fases anteriores sin commit; el SHA de HEAD solo identifica el origen, no todo el árbol evaluado. La auditoría de candidatos incluye hashes por archivo. No se modificaron main, FUGA_BASELINE, el código funcional ni las pruebas Android existentes durante esta fase. No hubo git add, commit, push, merge ni publicación de PR. Los resultados y evidencias SonarQube se conservaron.

Cambios de esta fase: .github/workflows/android-ci.yml, .gitattributes, .gitignore, README.md, un checksum AAPT2 Linux en gradle/verification-metadata.xml, auxiliares quality/ci y docs/quality. El README original solo tenía el título del repositorio; se preservó copia y se convirtió de UTF-16 a UTF-8 para documentación portable. Las evidencias locales se ignoran, sin eliminarlas.

## 3. Entorno y compatibilidad

| Componente | Configuración verificada o seleccionada |
|---|---|
| Gradle ejecutado | Wrapper/distribución 9.6.0 con SHA-256 oficial fijado |
| JAR de Wrapper | Coincide con checksum oficial de Gradle 9.1.0; puede iniciar la distribución 9.6.0 configurada |
| Android Gradle Plugin | 9.4.1; mínimo Gradle 9.6.0 y JDK 17 según documentación oficial |
| JDK local | OpenJDK JetBrains 25.0.3 |
| JDK CI | Temurin 25.0.3, artefacto Linux de release oficial verificado |
| Bytecode del aplicativo | Java 11, major 55 comprobado en Money.class compilado |
| Android SDK | compileSdk/targetSdk 37, paquete platforms;android-37.0; minSdk 26 |
| Build Tools | 36.0.0, sin reducir versiones del proyecto |
| Kotlin | Catálogo/plugin Compose 2.2.10; compilación Kotlin integrada por AGP |
| JaCoCo | 0.8.16, sin exclusiones funcionales nuevas |
| Python | CI 3.11; auxiliares de ejecución con biblioteca estándar |
| Runner | ubuntu-24.04 alojado por GitHub; ejecución remota pendiente |
| Emulador CI | Android 35, google_apis x86_64, KVM, 2 núcleos y 2 GiB |
| Emulador local | Pixel_8, Android 17 / API 37 |

Se preserva el SDK 37 del proyecto. El emulador API 35 es otro entorno de compatibilidad para la futura ejecución remota y no reemplaza la evaluación local API 37. [Compatibilidad oficial de AGP 9.4](https://developer.android.com/build/releases/agp-9-4-0-release-notes) y [matriz Java/Gradle](https://docs.gradle.org/current/userguide/compatibility.html).

## 4. Arquitectura del pipeline

```mermaid
flowchart TD
  E[Push o PR o ejecución manual] --> Q[Checkout y herramientas verificadas]
  Q --> B[APK debug y JUnit y Lint]
  B --> C[JaCoCo unitario y meta crítica 80 %]
  B --> A[Reportes disponibles y resumen]
  C --> A
  M[Selección manual full o focused] --> I[Emulador Android 35]
  I --> T[Instrumentación]
  T --> J[Cobertura combinada solo si aprueba]
  T --> D[Logs y reportes incluso ante fallos]
  L[PowerShell local autorizada] --> S[SonarQube Docker local]
```

Push a main/develop/development/dev/**/feature/**/fix/**/quality/**, PR a main y workflow_dispatch. Job unitario automático y job instrumentado manual independiente, predeterminado full. No hay pull_request_target, tokens Sonar, túneles, runner propio ni análisis dependiente de localhost. El APK se publica como artefacto técnico, no como despliegue.

## 5. Seguridad, caché y verificación

Permisos contents:read; checkout sin credenciales persistidas. Acciones fijadas a SHA completos contrastados con GitHub y sus definiciones descargadas; 14 usos corresponden a 7 acciones mantenidas. setup-gradle valida los JAR de Wrapper. Su caché se limita a caches/modules-2 y wrapper/dists y excluye configuración de usuario, init.d y configuración-cache. PR no escribe caché; el job instrumentado es solo lector. No se introduce un secreto de cifrado ni se almacenan credenciales.

La metadata anterior solo incluía AAPT2 Windows. Se añadió aapt2-9.4.1-15978811-linux.jar con SHA-256 contrastado con el checksum publicado en Google Maven. No se cambió la versión del artefacto ni se desactivó verificación. Las tareas usan --dependency-verification strict. La primera ejecución Linux todavía debe confirmar todas las dependencias nativas y conectividad del runner.

Timeouts: job unitario 30 minutos, job instrumentado 45 y paso de emulador 25, dejando margen para publicar diagnósticos tras fallo de ese paso. Concurrencia por workflow y PR/ref, cancelando ejecuciones anteriores. No hay continue-on-error. Pipefail conserva el fallo real de Gradle. El único || true de instrumentación protege logcat, sin modificar el resultado de pruebas.

## 6. Metodología de validación local

Se materializaron candidatos de publicación en una carpeta nueva ignorada .quality-snapshots, sin .git propio, local.properties ni builds previos. ANDROID_HOME apuntó al SDK instalado. Se ejecutaron assembleDebug, testDebugUnitTest, lintDebug y createDebugUnitTestCoverageReport con verificación estricta, sin configuration cache y con dos workers. La caché de dependencias del usuario se reutilizó: esto no equivale a una máquina Linux fría ni a un checkout de cambios ya publicados.

La compilación de la copia aislada fue satisfactoria: 54 tareas ejecutadas y duración Gradle de 1m 41s. Las fuentes Gradle y app/src de la copia se identifican mediante la auditoría/hash. Los ajustes posteriores de sintaxis del workflow no afectan esa compilación Android; se validaron sobre el YAML final. No se declara una ejecución de GitHub Actions por haber compilado localmente.

## 7. Resultados locales

| Actividad | Resultado real local | Evidencia Fase_05 |
|---|---|---|
| Compilación debug aislada | Aprobada | 03_Compilacion/checkout_build_unit_lint.txt |
| JUnit aplicativo | 42/42 aprobadas, 0 fallidas, 0 omitidas | 04_Pruebas/Unitarias_XML y Unitarias_HTML |
| Android Lint | 0 errores, 6 advertencias | 04_Pruebas/lint-results-debug.xml y HTML |
| Cobertura general de líneas unitaria | 147/1096 = 13.4124 % | 05_Cobertura/Unitaria/report.xml |
| Cobertura crítica unitaria | 147/150 = 98.00 % | 05_Cobertura/control_critico_unitario.txt |
| Meta crítica 80 % | Cumple con medición unitaria | 06_Artefactos/Resumen_Local/coverage.json |
| Controles Python del CI | 7/7 aprobados; no son pruebas del aplicativo | 02_Validacion_Workflow/controles_checkout.txt |
| actionlint 1.7.12 | Aprobado en YAML final, exit 0 | 02_Validacion_Workflow/actionlint_final_exit.txt |
| Sintaxis Bash | Aprobada con Git Bash -n | 02_Validacion_Workflow/bash_sintaxis_exit.txt |
| YAML y definición de inputs | Parser y pins/inputs verificados | 02_Validacion_Workflow/validacion_yaml.json |
| Suite instrumentada completa | Incompleta y no aprobada | 04_Pruebas/suite_completa_resultado.json |
| GitHub Actions remoto | Pendiente de publicación y ejecución real | Sin run ID ni URL de ejecución |

No se desactivaron reglas Android Lint. Las advertencias no equivalen a errores bloqueantes. Se conservó un error YAML inicial detectado por actionlint y su corrección; no se sobrescribió esa evidencia negativa con el resultado final. Las siete pruebas auxiliares verifican rechazo de cobertura inferior al objetivo, paquetes faltantes, denominador cero y reportes JUnit incompletos/fallidos/omitidos; no incrementan las 42 pruebas del aplicativo.

## 8. Cobertura y resumen automático

La política versionada define los paquetes completos domain/data/model y meta de líneas críticas 80 %. El auxiliar falla si no hay reporte, si falta un paquete o denominador, o si la medida está por debajo de la meta. La falta de medición no se presenta como 0 %. La comparación usa contadores crudos y conserva JSON aunque falle el control.

GITHUB_STEP_SUMMARY obtiene commit/ref del entorno GitHub y cantidades de XML reales. Reporta resultados de pasos, JUnit, Lint, cobertura general/crítica, APK existentes con hash, limitaciones y estado real de publicación de artefactos. En local se generó el mismo formato etiquetado LOCAL; no es una captura de GitHub ni simula una ejecución remota.

El 98.67 % crítico combinado y 59.85 % general combinado pertenecen a la fase anterior preservada. Esta fase mide 98.00 % crítico unitario y no los intercambia. No se generó cobertura combinada nueva tras la suite completa fallida. El job manual solo combina datos después de una ejecución instrumentada satisfactoria.

## 9. Diagnóstico de la suite completa

AndroidJUnitRunner seleccionó 28 pruebas. Hubo bloqueo sin progreso durante más de cinco minutos en NewCodeCoverageTest.dashboardShowsExactBalanceAndInvokesHistoryNavigation. Se guardaron TestRunner/logcat, estado de IME/actividad y solicitud de dump de hilos antes de detener la aplicación de prueba, sin borrar almacenamiento. La tarea terminó fallida tras la interrupción controlada.

JUnit registra 11 casos: 9 aprobados y 2 marcados fallidos. Uno es timeout de 60 segundos en AppFlowTest.P02_validExpenseAppearsInHistoryPersistsAndUpdatesBalance; el otro corresponde al caso interrumpido. No hay resultado de los 17 casos restantes: no se cuentan como omitidos ni aprobados. El parcial no acredita la suite de 28. Los archivos originales contienen los detalles; no se modificaron pruebas, aserciones ni límites.

La espera en Espresso/idle y el cambio de casos bloqueados entre ejecuciones son observaciones. No se ha demostrado la causa raíz en aplicación, IME, API 37 o framework. La suite focalizada aprobada de la fase anterior permanece como evidencia independiente. La futura ejecución en runner fresco debe conservar resultados negativos y no atribuir una solución al mero cambio de entorno.

## 10. SonarQube preservado

La respuesta real anterior del análisis local confirma Quality Gate OK y new_coverage 98.2 %, con referencia PREVIOUS_VERSION de 2026-12-14T16:25:55+0000 e improved-prompt03-f54161c81eab. La versión protegida continúa improved-prompt03-770ff653eab3. No se ejecutó análisis ni se modificó el servidor, periodo o proyectos durante esta fase. Se verificaron 881 archivos anteriores contra sus manifiestos: cero discrepancias.

El runner alojado no alcanza el localhost del usuario. No se configuran secretos Sonar en GitHub, túneles ni self-hosted. El gate local no se hereda como aprobación de CI. Los scripts locales siguen disponibles y la publicación de commits no autoriza alterar su referencia.

## 11. Artefactos y control de publicación

APK debug real y manifiesto SHA-256 en 06_Artefactos; reportes XML/HTML y resúmenes conservados por directorios. En GitHub se configura retención de 14 días. APK solo si assembleDebug fue satisfactorio; reportes disponibles mediante always(). Tener un APK descargable no acredita que toda la evaluación haya aprobado. Los límites globales del runner pueden impedir conservar todos los archivos en una cancelación abrupta.

.gitignore conserva fuera de Git las evidencias, .quality-snapshots, .idea, cachés, local.properties, .exec/.ec, APK y claves. No se eliminó evidencia. .gitattributes fija LF para Wrapper/scripts/YAML. La auditoría de candidatos revisa tamaño, rutas y patrones de secretos sin imprimir valores; no es una garantía exhaustiva de ausencia de secretos. Sonar-target, referencia, política, metadata y Wrapper están incluidos para configurar Gradle en un checkout limpio.

## 12. Trazabilidad y propuestas

Relacionado con Issue #4 para la evolución desde la evaluación inicial; #1–#3 mantienen sus alcances académicos. Nuevas incidencias propuestas, sin números ni publicación: bloqueo Espresso de la suite completa y primera validación remota Linux. PROPUESTA_COMMITS_FUGA.md organiza cambios acumulados por funcionalidad/regresión/seguridad/refactor/calidad/CI/documentación, sin atribuir contribuciones artificiales. PROPUESTA_PULL_REQUEST_FUGA.md describe el alcance final desde main, riesgos y criterios de revisión.

El objetivo de calidad se relaciona con fiabilidad (detección de regresiones), mantenibilidad (controles automatizados y trazabilidad), seguridad (integridad de dependencias/credenciales) y adecuación funcional (pruebas de negocio). No es certificación ISO/IEC 25010:2023 ni cumplimiento íntegro de la rúbrica.

## 13. Limitaciones y configuración pendiente

No existe ejecución real de este workflow en GitHub ni evidencia de artefactos descargados de Actions. Windows/JBR y Linux/Temurin, SDK/imagen/KVM/red y claves debug difieren. No se promete identidad binaria entre APK de distintas máquinas. El entorno SDK y los pasos remotos deben comprobarse en su primera ejecución.

Después de autorización: revisar candidatos, organizar commits y publicar la rama. El push activa el job automático. workflow_dispatch requiere el archivo en la rama predeterminada para su disponibilidad; revisar el PR antes de cualquier merge. Comprobar política de Actions, disponibilidad de runner/KVM/cuota, retención de artefactos y registrar URL/run ID/SHA. Configurar checks obligatorios solo después de verificar su primera ejecución. No añadir secretos Sonar ni permisos globales de escritura.

## 14. Capturas reales necesarias

1. Primera ejecución Actions con nombre, SHA, rama y estado de cada job.
2. Resumen real con conteos JUnit, Lint y cobertura unitaria.
3. Lista de artefactos y descarga del APK/reportes.
4. Job manual full/focused con API y resultados visibles; guardar fallos si existen.
5. Reportes HTML de pruebas/Lint/JaCoCo abiertos en su ejecución correspondiente.
6. PR y checks una vez publicado con autorización; no simular imágenes ni URL/run ID.

## 15. Conclusión

CI y entrega técnica están implementadas y validadas localmente en sintaxis, controles y compilación aislada. JUnit y Lint pasan, y la cobertura crítica unitaria supera la meta sin usar el valor combinado. La suite completa permanece bloqueada y la operación real de GitHub Actions requiere publicación autorizada y evidencia remota. No se publicó ni fusionó trabajo.

## 16. Registro de evidencias y referencias

Evidencias de trabajo: Fase_05/01_Configuracion_CI a 08_Informe; copia externa según ubicacion_entrega.txt. Conservar manifiesto SHA-256 y auditoría de candidatos junto con logs y reportes originales. La documentación reproducible está en docs/quality; el paquete local de evidencia no se versiona completo.

- [AGP 9.4](https://developer.android.com/build/releases/agp-9-4-0-release-notes).
- [Compatibilidad Gradle](https://docs.gradle.org/current/userguide/compatibility.html).
- [Imagen Ubuntu 24.04](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md).
- [Gradle Actions](https://github.com/gradle/actions) y definiciones fijadas en 01_Configuracion_CI.
- [Android Emulator Runner](https://github.com/ReactiveCircus/android-emulator-runner).
- [actionlint](https://github.com/rhysd/actionlint).
- Datos primarios internos: reportes Gradle, XML/HTML, JSON de configuración/checksums, source candidates y diagnóstico local conservados.
