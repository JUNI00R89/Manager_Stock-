# Política de seguridad

## Versiones con soporte

| Versión | Soporte |
|---|---|
| `main` (en construcción, < 1.0.0) | Sí |

## Cómo reportar una vulnerabilidad

**No abra un issue público** para reportar una vulnerabilidad.

1. Use el reporte privado de GitHub: pestaña **Security → Report a
   vulnerability** del repositorio.
2. Si no está disponible, escriba directamente al responsable de calidad y
   seguridad, Fabián Marín Montoya ([@FABIAN-00906](https://github.com/FABIAN-00906)),
   con copia al líder técnico ([@JUNI00R89](https://github.com/JUNI00R89)).

Incluya: descripción, pasos para reproducir, versión o commit afectado e
impacto estimado. No incluya datos personales reales ni credenciales.

## Tratamiento

| Paso | Plazo objetivo |
|---|---|
| Acuse de recibo | 3 días hábiles |
| Evaluación y severidad | 7 días hábiles |
| Corrección (rama `fix/` o `hotfix/` con prueba de regresión) | Según severidad |
| Registro en `CHANGELOG.md` (sección Security) | Al mezclar la corrección |

## Prácticas del proyecto

- Ningún secreto se versiona: solo `.env.example` con valores ficticios.
- Las contraseñas se guardan con PBKDF2-HMAC-SHA256 y sal individual; las
  sesiones Bearer guardan solo el hash del token.
- El CI audita dependencias (`npm audit`, `pip-audit`) en cada pull request.
- Si un secreto llega a subirse por error: revocarlo de inmediato, eliminarlo
  del historial y avisar al responsable de seguridad.
