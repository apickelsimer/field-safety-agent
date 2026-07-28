# Stage 1: Build frontend
FROM node:20-slim AS frontend-builder

WORKDIR /frontend
COPY ./frontend/package.json ./
RUN npm install --legacy-peer-deps --registry=https://registry.npmjs.org
COPY ./frontend ./
RUN npx vite build

# Stage 2: Python backend
FROM python:3.11-slim

RUN pip install --no-cache-dir uv==0.8.13

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY ./pyproject.toml ./README.md ./uv.lock* ./requirements.txt ./
RUN uv pip install --system --no-cache-dir -r requirements.txt

COPY ./app ./app
COPY ./data ./data
COPY ./scripts ./scripts

# Copy built frontend from stage 1
COPY --from=frontend-builder /frontend/dist ./frontend/dist

EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
