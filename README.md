# FUGA — TRABAJO-FINAL-CALIDAD

[![FUGA - Android Quality CI](https://github.com/gsayag/TRABAJO-FINAL-CALIDAD/actions/workflows/android-ci.yml/badge.svg?branch=main)](https://github.com/gsayag/TRABAJO-FINAL-CALIDAD/actions/workflows/android-ci.yml?query=branch%3Amain)

Aplicación Android de gestión de gastos personales para Calidad de Software de Ingeniería de Sistemas, UNSA. Registra ingresos/gastos, consulta movimientos, filtra periodos y analiza categorías. Kotlin, Jetpack Compose y persistencia SharedPreferences/JSON; importes en céntimos enteros.

## Requisitos

- Gradle Wrapper 9.6.0, AGP 9.4.1; CI selecciona Temurin 25.0.3. El bytecode objetivo Java 11 es distinto del JDK que ejecuta Gradle.
- Android SDK: `platforms;android-37.0`, `build-tools;36.0.0`, platform-tools. compileSdk/targetSdk 37; minSdk 26.
- Catálogo Kotlin/Compose plugin 2.2.10; JaCoCo 0.8.16; Python 3.11 para controles y resúmenes.

Configurar ANDROID_HOME/ANDROID_SDK_ROOT o el SDK de Android Studio. local.properties no se publica. Incluir quality/sonar-target.properties y gradle/verification-metadata.xml al preparar los commits: el checkout los necesita para configurar Gradle.

## Compilación, pruebas y Lint

```powershell
.\gradlew.bat :app:assembleDebug --dependency-verification strict
.\gradlew.bat :app:testDebugUnitTest --dependency-verification strict
.\gradlew.bat :app:lintDebug --dependency-verification strict
.\gradlew.bat :app:createDebugUnitTestCoverageReport --dependency-verification strict
python quality/ci/coverage.py --xml app/build/reports/coverage/test/debug/report.xml --scope unit --output ci-results/unit/coverage.json
```

En Linux/macOS sustituir `.\gradlew.bat` por `bash gradlew`. APK: app/build/outputs/apk/debug/app-debug.apk. Reportes: app/build/reports y app/build/test-results/testDebugUnitTest.

Los checksums incluyen AAPT2 Windows/Linux. Una dependencia nueva requiere revisar su procedencia y registrar metadatos; no desactivar la verificación.

## Instrumentación y cobertura combinada

```powershell
.\gradlew.bat :app:connectedDebugAndroidTest
if ($LASTEXITCODE -ne 0) { throw "Suite instrumentada no aprobada" }
.\gradlew.bat :app:fugaCombinedDebugCoverage --no-configuration-cache
python quality/ci/coverage.py --xml app/build/reports/coverage/combined/debug/report.xml --scope combined --output ci-results/instrumented/coverage.json
```

Para ejecutar únicamente las seis pruebas de New Code:

```powershell
.\gradlew.bat :app:connectedDebugAndroidTest "-Pandroid.testInstrumentationRunnerArguments.class=com.example.myapplication.NewCodeCoverageTest"
```

Cobertura unitaria y combinada se conservan separadas. Meta de líneas críticas >=80 % para los paquetes completos domain/data/model, según quality/measurement-policy.json. No se atribuye ese porcentaje a toda la interfaz. Una suite focalizada no acredita la suite completa; existe un bloqueo Espresso pendiente de diagnóstico en la suite local completa.

## Integración continua y artefactos

[Workflow](.github/workflows/android-ci.yml): push a main/ramas de desarrollo y calidad, PR a main y ejecución manual. El job automático Ubuntu 24.04 verifica Wrapper, APK, JUnit, Lint y cobertura unitaria. El control falla por cobertura crítica inferior al 80 % o por falta de medición. Los errores conservan su estado y los reportes disponibles.

El emulador se selecciona manualmente (full/focused/none; predeterminado full). Android 35 es un entorno adicional de compatibilidad; compileSdk/targetSdk permanecen en 37. Sus fallos o timeouts bloquean ese job. No hay reintentos para convertirlos en aprobación.

Artefactos durante 14 días: APK debug, XML/HTML JUnit, Lint, JaCoCo, diagnósticos y resumen. Descargar en Actions → ejecución → Artifacts. El APK es una entrega técnica, sin despliegue a Google Play. Los hashes permiten trazabilidad; claves debug efímeras y diferencias de entorno impiden prometer identidad binaria entre máquinas.

El badge oficial es dinámico y representa `main`. Consulta el run, sus checks y artefactos para comprobar el resultado remoto; los resultados locales no acreditan GitHub Actions. Las pruebas instrumentadas se ejecutan mediante `workflow_dispatch`, seleccionando `full` o `focused`.

## SonarQube local

El runner alojado no accede al contenedor en http://localhost:9000. CI no ejecuta Sonar ni hereda su Quality Gate; no hay túneles, runners propios ni secretos Sonar en GitHub.

En la PowerShell con SONAR_TOKEN en memoria:

```powershell
.\quality\analizar-improved.ps1 -AnalysisVersion "improved-prompt03-770ff653eab3" -CombinedCoverage
```

Conservar quality/new-code-reference.json: versión y referencia se verifican antes/después. El hash de fuentes se guarda por separado. No publicar tokens ni cambiar el periodo para aprobar.

La cobertura combinada exige una ejecución instrumentada aprobada. Si la última ejecución falló, recrear sus datos con una suite aprobada antes de analizar; el comando focalizado aparece arriba. Los reportes históricos conservan su fecha y alcance.

## Documentación

- [Guía del pipeline](docs/quality/GUIA_EJECUCION_PIPELINE.md).
- [Informe CI/CD](docs/quality/INFORME_CI_CD_FUGA.md).
- [Propuesta de commits](docs/quality/PROPUESTA_COMMITS_FUGA.md).
- [Propuesta de Pull Request](docs/quality/PROPUESTA_PULL_REQUEST_FUGA.md).

Las evidencias voluminosas permanecen localmente, ignoradas por Git. Los scripts, pruebas, configuración y documentos de reproducción sí deben versionarse.
