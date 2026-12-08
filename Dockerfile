# Stage 1: build the web client into /web/dist
FROM public.ecr.aws/docker/library/node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npx vite build --outDir dist

# Stage 2: FastAPI server + Lambda Web Adapter (streams SSE through the Function URL)
FROM public.ecr.aws/docker/library/python:3.12-slim
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:1.1.0 /lambda-adapter /opt/extensions/lambda-adapter
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY server/app.py ./
COPY --from=web /web/dist ./static
ENV PORT=8080 STATIC_DIR=/app/static
CMD [".venv/bin/python", "app.py"]
