# Guía de ejecución del pipeline FUGA

## Entorno y flujo

Workflow: FUGA - Android Quality CI. Ubuntu 24.04, Temurin 25.0.3, Wrapper 9.6.0, AGP 9.4.1, SDK 37.0 y Build Tools 36.0.0. Acciones fijadas a SHA completos. Bytecode Java 11 y JDK del build son configuraciones distintas. Python 3.11 procesa reportes con su biblioteca estándar.

Push a main/develop/development/dev/**/feature/**/fix/**/quality/** y PR a main ejecutan compilación, JUnit, Lint, cobertura unitaria y meta crítica de 80 %. Se cancelan ejecuciones anteriores del mismo grupo. Permisos contents:read, checkout sin credenciales persistidas, caché de artefactos/distribuciones Gradle sin configuración de usuario. PR no escribe caché. No se usa continue-on-error.

Los pasos independientes y la publicación de diagnósticos no borran fallos anteriores. Reportes faltantes son no medidos. El resumen extrae cantidades de XML y obtiene SHA/rama de GitHub. En PR, el SHA puede corresponder al merge de prueba preparado por GitHub.

## Primera ejecución remota

Todavía no hay ejecución real de este workflow validada en GitHub. Publicar después de revisar y autorizar los commits. Abrir https://github.com/gsayag/TRABAJO-FINAL-CALIDAD/actions/workflows/android-ci.yml y conservar URL, run ID, SHA, logs y artefactos. Confirmar pasos y reportes descargados.

workflow_dispatch requiere el archivo en la rama predeterminada para su registro/disponibilidad manual. Puede requerir incorporar el PR a main tras revisión autorizada; no fusionar para simular una validación. Una vez disponible: Actions → workflow → Run workflow → rama → instrumented=full/focused/none. Predeterminado full.

## Emulador

Job independiente. Android 35/google_apis x86_64, KVM, dos núcleos, 2 GiB y animaciones desactivadas. compileSdk/targetSdk permanecen en 37. Es un entorno adicional de compatibilidad; no sustituye la evidencia local Android 37 ni valida todos los dispositivos.

full ejecuta toda la suite; focused filtra NewCodeCoverageTest. Si falla, no se genera cobertura combinada. Job instrumentado: 45 minutos; job unitario: 30. Los timeouts globales pueden impedir recoger todos los diagnósticos. El único `|| true` del script protege la recogida secundaria de logcat, no las pruebas.

La ejecución local completa experimentó espera prolongada de Espresso. No se retiraron aserciones ni se aumentaron timeouts. Reportes parciales/crashes no acreditan una suite completa. Conservar caso, stack y entorno si se reproduce en el runner fresco. Cambiar API o desactivar animaciones no demuestra por sí solo una causa raíz resuelta.

## Artefactos y resumen

Retención: 14 días. APK solo tras assembleDebug satisfactorio; XML/HTML y logs disponibles con always(), incluso ante fallos. GITHUB_STEP_SUMMARY muestra medidas reales y estado de publicación. Publicar un archivo no convierte el job fallido en aprobado.

- APK: app/build/outputs/apk/debug/*.apk.
- JUnit: app/build/test-results/testDebugUnitTest y app/build/reports/tests.
- Lint: app/build/reports/lint-results-debug.*.
- JaCoCo unitaria: app/build/reports/coverage/test/debug/.
- JaCoCo combinada: app/build/reports/coverage/combined/debug/.
- Instrumentadas: app/build/outputs/androidTest-results y app/build/reports/androidTests.
- Resumen y logs: ci-results/unit y ci-results/instrumented.

## Controles locales

```powershell
python -m unittest discover -s quality/ci/tests -v
python quality/ci/audit_checkout.py --output ci-results/audit.json
python quality/ci/coverage.py --xml app/build/reports/coverage/test/debug/report.xml --scope unit --output ci-results/unit/coverage.json
python quality/ci/summary.py --mode unit --output ci-results/unit
```

--snapshot .quality-snapshots/nombre-nuevo materializa candidatos para comprobar el checkout sin .git, local.properties ni builds previos. No sobrescribe directorios ni hace git add. Compilar usando ANDROID_HOME. Una caché local existente no equivale a un runner Linux frío.

La validación YAML local utiliza PyYAML del entorno de evaluación. Los auxiliares del workflow solo requieren biblioteca estándar. La aceptación completa de expresiones, paquetes SDK y acciones se confirma mediante ejecución remota.

Para validar cambios del workflow con actionlint disponible y Bash:

```bash
actionlint -no-color .github/workflows/android-ci.yml
bash -n quality/ci/run-instrumented.sh
```

La evaluación local utilizó actionlint 1.7.12 portátil, contrastado con su checksum de publicación. No es necesario instalarlo para compilar el aplicativo.

## Sonar y configuración GitHub

CI no invoca sonar ni utiliza SONAR_TOKEN. Mantener scripts locales y referencia protegida. Passed con 98.2 % pertenece a la evaluación local preservada, no a GitHub Actions. No crear secretos Sonar, túneles ni runners propios.

Activar Actions si el repositorio lo restringe; comprobar que la política permita las acciones mantenidas fijadas. Configurar branch protection después de que exista el check remoto y se haya revisado su primera ejecución. No hay signing release ni despliegue a Google Play.
