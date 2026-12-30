# Stage 1: Build React 19 + TypeScript Frontend
FROM node:22-alpine AS ui-builder
WORKDIR /build/ui
COPY ui/package.json ui/package-lock.json ./
RUN npm ci --no-fund --no-audit --ignore-scripts
COPY ui/ ./
COPY cloud/ /build/cloud/
RUN npm run build

# Stage 2: Hardened Python 3.12 Runtime
FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    KHIETLABS_BIND=0.0.0.0 \
    KHIETLABS_PORT=8080 \
    KHIETLABS_PUBLIC_HOST=localhost:8080

RUN groupadd -r khietlabs && useradd -r -g khietlabs -d /app -s /sbin/nologin khietlabs
WORKDIR /app

COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock

COPY pyproject.toml check_shift.py reconcile.py ./
COPY shiftops/ ./shiftops/
COPY --from=ui-builder /build/shiftops/static ./shiftops/static

RUN mkdir -p /data && chown -R khietlabs:khietlabs /app /data
VOLUME ["/data"]
USER khietlabs
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=3)"

CMD ["python", "-B", "-m", "shiftops.server", "--no-browser", "--store", "/data/shifts.db"]
