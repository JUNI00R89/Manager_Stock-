## Resumen
<!-- Qué cambia y por qué. -->

## Requisito relacionado
<!-- RF, RNF, HU, incidencia o tarea. Ej.: RF-03, HU-07, #12. Etapa del plan si aplica. -->

## Tipo de cambio
- [ ] Funcional (`feat`)
- [ ] Corrección (`fix`)
- [ ] Técnico (`refactor`, `ci`, `chore`, `test`)
- [ ] Documental (`docs`)

## Pruebas
<!-- Comandos ejecutados y resultado (copie el resumen de la salida). -->
```
.venv\Scripts\python.exe -m pytest
npm test
npm run build
```

## Capturas / evidencia
<!-- Obligatorio si hay cambio visible. Enlace la fila EV-### de docs/evidence/README.md. -->

## Riesgos
<!-- Impactos, compatibilidad con datos existentes, módulos afectados. -->

## Migraciones
- [ ] No
- [ ] Sí — procedimiento:

## Checklist
- [ ] Lint / build sin errores
- [ ] Pruebas nuevas o actualizadas y en verde
- [ ] Sin secretos, `.env` reales, bases de datos ni datos personales
- [ ] `CHANGELOG.md` ([Unreleased]) actualizado
- [ ] `docs/evidence/README.md` actualizado
- [ ] ADR agregado si hubo una decisión técnica
- [ ] `docs/declaracion-ia.md` actualizado si se usó IA
- [ ] Documentación afectada actualizada
