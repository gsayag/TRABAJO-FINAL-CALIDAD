FUGA podía perder precisión al convertir importes y sustituir información dañada por movimientos de demostración. Los cambios conservan céntimos enteros, validan entradas, calculan periodos dinámicos y notifican errores de persistencia sin reemplazar silenciosamente registros. Se mantienen las operaciones y el diseño, compartiendo encabezados/paneles repetidos y añadiendo regresiones de negocio y Compose.

El workflow Android incorpora compilación debug, JUnit, Lint, cobertura unitaria crítica y artefactos descargables. Un job manual independiente ejecuta Compose completo o focalizado y combina cobertura únicamente después de pruebas satisfactorias. Acciones fijadas a SHA, permisos de lectura, verificación del Wrapper y checksums AAPT2 Windows/Linux. Las evidencias voluminosas y configuraciones locales se conservan fuera de Git.

SonarQube permanece local: CI no depende de localhost ni utiliza su token. No se altera la versión ni el periodo protegido de New Code. Relacionado con #4 para la evaluación inicial; las incidencias adicionales requieren creación y revisión independientes.

Validación local:

- Copia aislada de candidatos sin local.properties ni builds anteriores: compilación aprobada, 42/42 unitarias, Lint 0 errores y 6 advertencias.
- Cobertura crítica unitaria 147/150 líneas (98,00 %), frente a meta de 80 %; no confundir con cobertura combinada.
- actionlint y sintaxis Bash aprobados; 7/7 controles auxiliares de reportes aprobados.
- Suite instrumentada completa no aprobada: 28 seleccionadas, 11 registros parciales, un timeout y una interrupción controlada; diagnóstico conservado.

Pendiente antes de acreditar operación remota: primera ejecución GitHub Actions con URL/run ID/SHA y revisión de artefactos. Mantener abierto el diagnóstico de sincronización hasta ejecutar la suite completa de manera verificable. Un APK generado o el Quality Gate local no equivalen a aprobación de todo el CI. No incluye despliegue a Google Play.
