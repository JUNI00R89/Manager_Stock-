# Changelog

Todos los cambios relevantes del proyecto se registran en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el proyecto usa [Versionado Semántico](https://semver.org/lang/es/).
Categorías: Added, Changed, Deprecated, Removed, Fixed, Security.

## [Unreleased]

### Added
- Repositorio oficial con `.gitignore`, README inicial y `.gitattributes`.
- Configuración base: dependencias de npm y Python, `package-lock.json`,
  Vite, TypeScript, PostCSS, Vitest, pytest y `.env.example` comentado.
- Licencia propietaria y atribuciones de terceros.
- Este CHANGELOG.
- Guías de colaboración (`CONTRIBUTING.md`, con equipo y roles) y de
  seguridad (`SECURITY.md`).
- `.github/CODEOWNERS`, plantilla de pull request y plantillas de issues
  (historia, defecto y tarea técnica).
- Estructura de `docs/` (adr, architecture, api, data, security, testing,
  operations, evidence), matriz de evidencias y registro de pendientes.
- Plan de etapas (`docs/plan-etapas.md`) y declaración de uso de IA.
- ADR-001 (stack FastAPI + SQLite + React/Vite) y ADR-002 (flujo de ramas).

### Removed
- Del prototipo no pasan la app de escritorio (Electron) ni el resolvedor de
  assets de Figma Make, que no se usaba.
