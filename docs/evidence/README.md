# Matriz de evidencias

Cada evidencia enlaza un requisito con su prueba y el commit o PR que la
produjo. Convención de IDs según la guía: EV-### (evidencia), CP-## (caso de
prueba), ADR-### (decisión), DEP-## (despliegue).

| ID | Requisito / elemento trazado | Prueba / evidencia | Commit / PR | Responsable del módulo | Estado |
|---|---|---|---|---|---|
| EV-001 | Gobierno del repositorio (guía ADSO §3, §6, §7) | Revisión del PR de la etapa 0: archivos raíz, CODEOWNERS y plantillas | Rama `chore/base-repo` | Frank Junior Benítez Mosquera | En revisión |
| EV-002 | Decisiones técnicas documentadas (guía §9.1, verificación 14) | ADR-001 y ADR-002 en `docs/adr/` | Rama `chore/base-repo` | Frank Junior Benítez Mosquera | En revisión |
| EV-003 | CI/CD: instalación desde lockfile, pruebas, build y auditoría de dependencias (guía §12) | Ejecución del workflow `CI` en el PR de la etapa 1 (pestaña Actions) | Rama `ci/pipeline` | Fabián Marín Montoya | En revisión |
