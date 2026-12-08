# Atribuciones y licencias de terceros

Manager Stock usa componentes de terceros que conservan sus propias licencias.
La lista completa de dependencias y versiones está en `package.json`,
`package-lock.json` y `backend/requirements*.txt`.

| Elemento | Fuente | Licencia | Compatibilidad revisada | Atribución requerida |
|---|---|---|---|---|
| Componentes de interfaz (`src/app/components/ui/`) | [shadcn/ui](https://ui.shadcn.com/) | [MIT](https://github.com/shadcn-ui/ui/blob/main/LICENSE.md) | Sí | Sí (este archivo) |
| React, React DOM | npm | MIT | Sí | No |
| Radix UI | npm | MIT | Sí | No |
| Tailwind CSS | npm | MIT | Sí | No |
| lucide-react (iconos) | npm | ISC | Sí | No |
| Recharts | npm | MIT | Sí | No |
| Firebase JS SDK | npm | Apache-2.0 | Sí | Sí, al distribuir |
| ZXing (`@zxing/library`, lectura de códigos de barras con la cámara) | npm | Apache-2.0 | Sí | Sí, al distribuir |
| ZXing core 3.5.3 (`lector-bluetooth/lib/core-3.5.3.jar`, lectura en la app Android del lector; licencia y aviso en `lector-bluetooth/`) | Maven Central | Apache-2.0 | Sí | Sí, al distribuir |
| FastAPI, Uvicorn, HTTPX | PyPI | MIT / BSD-3-Clause | Sí | No |
| openpyxl (leer y crear Excel) | PyPI | MIT | Sí | No |
| Prettier (formato, solo desarrollo) | npm | MIT | Sí | No |
| Fuentes Inter, Outfit, DM Sans | Google Fonts | SIL OFL 1.1 | Sí | No |

Esta tabla se completa en cada etapa cuando entra una dependencia nueva.
