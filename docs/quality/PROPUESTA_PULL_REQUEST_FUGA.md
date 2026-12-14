# Propuesta de Pull Request

## Título

Mejorar integridad financiera y automatizar controles Android de FUGA

## Base y rama

Base: main. Head: quality/fuga-improvements. Propuesta local; no se creó ni publicó PR.

## Descripción propuesta

La versión original podía perder precisión al registrar importes y presentaba limitaciones en periodos y manejo de almacenamiento dañado. Las mejoras preservan céntimos enteros, validan entradas, calculan periodos dinámicos y notifican errores de persistencia sin sustituir silenciosamente información. Se mantienen las operaciones y el diseño del aplicativo, con componentes repetidos compartidos y pruebas de regresión.

Se añade integración continua con GitHub Actions para verificar Wrapper, compilación debug, JUnit, Android Lint y cobertura unitaria crítica, además de publicar APK y reportes con trazabilidad al SHA. Un job manual independiente permite ejecutar la suite Compose completa o focalizada y generar cobertura combinada solo después de pruebas satisfactorias. Las acciones se fijan a SHA; los checksums incluyen AAPT2 Linux y Windows. Se excluyen de publicación las evidencias voluminosas y configuraciones locales conservadas en disco.

La evaluación SonarQube local permanece independiente: el runner alojado no alcanza localhost:9000. No se exponen servicios, no se añaden secretos Sonar ni se altera su periodo de New Code o versión protegida.

## Validación

Consultar INFORME_CI_CD_FUGA.md y Fase_05 para resultados reales locales, controles auxiliares y checkout materializado. El workflow aún requiere una ejecución real en GitHub; YAML válido no acredita su funcionamiento remoto. La suite completa local quedó incompleta por bloqueo de sincronización y no se declara aprobada. El Quality Gate local aprobado no es un resultado de CI.

## Relación con incidencias

Relacionado con #4 (evaluación inicial). Conservar trazabilidad de defectos y pruebas en las propuestas locales de fases anteriores. Proponer incidencias para la sincronización Espresso y la primera validación remota; asignar sus números únicamente después de crearlas con autorización.

## Criterios de revisión

- Revisar cambios acumulados desde 24c185e; no confundir el alcance total con solo el nuevo workflow.
- Confirmar manejo monetario, persistencia y periodos con las pruebas existentes, sin aserciones retiradas.
- Confirmar que main y FUGA_BASELINE no fueron modificados por esta intervención.
- Verificar checkout con scripts/configuración completos, sin local.properties ni datos financieros reales.
- Revisar pins y permisos; no incluir tokens, APK, .exec/.ec, cachés o evidencias voluminosas.
- Revisar reportes XML/HTML y distinguir cobertura unitaria, combinada y Sonar.
- Completar primera ejecución remota y revisar artefactos antes de configurar checks obligatorios.
- Mantener abierto el diagnóstico instrumentado hasta una ejecución completa verificable.

## Riesgos y límites

Disponibilidad de SDK/imagen/KVM y de red en GitHub pendiente de comprobar; runtime CI Android 35 y local Android 37 tienen distinto alcance. El APK debug no es un despliegue ni promete identidad binaria entre entornos. Se conservan fallos; no se propone reducir umbrales ni usar continue-on-error.

## Comando posterior a publicación autorizada

```powershell
gh pr create --base main --head quality/fuga-improvements --title "Mejorar integridad financiera y automatizar controles Android de FUGA" --body-file docs/quality/PR_BODY_FUGA.md
```

El cuerpo listo para revisión está en PR_BODY_FUGA.md. No se ejecutó este comando ni merge automático.
