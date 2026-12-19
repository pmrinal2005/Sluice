FROM node:22-slim AS web
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npx vite build web
FROM python:3.12-slim
WORKDIR /app
ENV MALLOC_ARENA_MAX=2 PYTHONDONTWRITEBYTECODE=1
COPY api api
COPY pyproject.toml providers.json prices.json ./
RUN pip install --no-cache-dir .
COPY db db
COPY policies policies
COPY models models
COPY corpora corpora
COPY --from=web /app/web/dist web/dist
USER nobody
CMD ["sh","-c","exec uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-3000} --workers 1 --loop asyncio --http h11 --no-access-log --timeout-graceful-shutdown 4"]
