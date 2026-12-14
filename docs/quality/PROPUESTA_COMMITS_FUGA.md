# Propuesta de commits FUGA

Rama quality/fuga-improvements. HEAD sigue en 24c185e; existen cambios de varias intervenciones sin commit. No se ejecutó git add, commit, push ni merge. Revisar hunks y autoría real antes de dividirlos; no atribuir aportes a integrantes por conveniencia académica.

## Secuencia propuesta

1. `fix(finance): preserve cents and period-aware financial totals`: cambios funcionales coordinados en domain, modelo, repositorio, formulario y consumidores. Mantener el conjunto compilable; separar por defecto solo si cada commit conserva compatibilidad. Relacionar con evaluación #4 y propuestas de defectos, sin inventar números.
2. `test(finance): add monetary date and persistence regressions`: FinanceTest, PersistenceUnitTest, CategoryRegressionTest, FinancialEdgeCasesTest y pruebas Android relacionadas. Conservar evidencias RED/GREEN ya existentes sin inventar un historial de ejecución entre commits.
3. `fix(security): harden storage and release configuration`: error de restauración, política cleartext, backup y ofuscación, con sus pruebas. Revisar dependencias entre cambios anteriores.
4. `refactor(ui): reuse headings and transaction panels`: ScreenSections y consumidores; cálculo de categorías testeable y orden compartido. Mantener diseño y aserciones.
5. `build(quality): configure jacoco and protect sonar reference`: configuración de cobertura y scripts locales de Sonar; versión/referencia protegidas, sin credenciales. La configuración de indexación actual debe conservarse.
6. `test(ui): cover new compose components and financial category boundaries`: NewCodeCoverageTest y regresiones adicionales cuando no se hayan incluido en el grupo de tests anterior. No duplicar archivos en dos commits.
7. `ci(android): verify builds tests lint and publish reports`: workflow, auxiliares quality/ci, controles del resumen, checksum AAPT2 Linux y normalización de scripts. No incluir evidencias, APK, .exec/.ec ni cachés.
8. `docs(quality): document reproducible android quality workflow`: README y docs/quality.

Los archivos Gradle contienen hunks de varios grupos; usar revisión interactiva después de autorización. La verificación de dependencias debe acompañar al primer commit que necesite cada artefacto. No dejar commits incapaces de configurar Gradle por omitir quality/sonar-target.properties o gradle/verification-metadata.xml. Ejecutar compilación/JUnit sobre cada punto de corte real antes de afirmar que es independiente.

## Nuevas incidencias propuestas

- Diagnosticar bloqueo intermitente Espresso en la suite completa. Prioridad P1 de validación; causa funcional no confirmada. Evidencia local Fase_05/04_Pruebas: 28 casos seleccionados, interrupción tras espera prolongada, reporte parcial. Aceptación: reproducir/diagnosticar, preservar aserciones y lograr suite completa en entorno identificado; una ejecución focalizada no cierra esta incidencia.
- Validar primera ejecución GitHub Actions en checkout Linux. Prioridad P1 de integración. Aceptación: URL/run ID/SHA, tareas aprobadas, artefactos descargables, cobertura calculada y ausencia de credenciales. No cerrar con validación YAML local.

No se publicaron Issues ni se asignaron números. #1–#3 corresponden a necesidad/viabilidad/plan; #4 documenta la evaluación inicial y es el vínculo conocido para la evolución técnica.

## Publicación posterior a autorización

No usar git add . sin revisar candidatos. Comprobar `python quality/ci/audit_checkout.py --output ci-results/audit.json`, `git status`, `git diff --check` y los diffs por archivo. Tras preparar los commits autorizados:

```powershell
git log --oneline main..quality/fuga-improvements
git status
git push -u origin quality/fuga-improvements
```

Ejecutar push antes de crear commits no publicaría estas modificaciones locales. No se ejecutaron los comandos de publicación.
