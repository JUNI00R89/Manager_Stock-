# Manager Stock — imagen de producción: web (Vite) + API (FastAPI) en un solo servicio.
# Los datos (SQLite, fotos y copias) viven en /data: monte ahí un volumen persistente.

# Imágenes base oficiales (se pueden cambiar por un espejo, p. ej. public.ecr.aws/docker/library/...).
ARG NODE_IMAGE=node:20-bookworm-slim
ARG PYTHON_IMAGE=python:3.13-slim

# 1) Compilar el frontend
FROM ${NODE_IMAGE} AS web
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY index.html vite.config.ts tsconfig.json postcss.config.mjs ./
COPY public ./public
COPY src ./src
# La API se sirve en el mismo dominio: /api
ENV VITE_API_URL=/api
RUN npm run build

# 2) API + archivos estáticos
FROM ${PYTHON_IMAGE}
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MANAGER_STOCK_DB=/data/manager_stock.db \
    MANAGER_STOCK_BACKUP_DIR=/data/backups \
    MANAGER_STOCK_FRONTEND_DIST=/app/dist \
    MANAGER_STOCK_ENV=production
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt \
    && useradd --system --uid 10001 --home /app app
COPY backend ./backend
COPY database ./database
COPY scripts ./scripts
COPY --from=web /app/dist ./dist
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod 0755 /usr/local/bin/docker-entrypoint.sh && rm -rf backend/tests backend/data
EXPOSE 8000
ENTRYPOINT ["docker-entrypoint.sh"]
