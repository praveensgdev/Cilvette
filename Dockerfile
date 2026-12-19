FROM node:24-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS frontend
WORKDIR /ui
RUN npm install -g pnpm@12.4.2
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend .
RUN pnpm build && node notices.mjs
FROM ghcr.io/astral-sh/uv:0.13.8@sha256:5cc1805e2426484abca4ad46ea783bab281fdb225fd82d8ce6d66a81254bac85 AS uv
FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0=1.56.3-1 libpangoft2-1.0-0=1.56.3-1 fontconfig=2.15.0-2.3 \
    libharfbuzz0b=10.2.0-1+deb13u1 libfreetype6=2.13.3+dfsg-1+deb13u2 \
    fonts-liberation=1:2.1.5-3 fonts-crosextra-carlito=20230309-2 \
    fonts-lmodern=2.005-1 fonts-lato=2.015-1 fonts-open-sans=1.11-2 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN --mount=from=uv,source=/uv,target=/usr/local/bin/uv uv sync --no-cache --locked --no-install-project && uv pip list --format freeze > python-packages.txt && dpkg-query -W > debian-packages.txt
ENV SOURCE_DATE_EPOCH=1767225600 PATH="/app/.venv/bin:$PATH" HOME=/tmp FONTCONFIG_FILE=/app/fonts.conf PYTHONDONTWRITEBYTECODE=1
COPY fonts /app/fonts
COPY backend/vitacraft vitacraft
COPY backend/tests tests
COPY backend/fonts.conf .
COPY --from=frontend /ui/dist static
RUN mkdir /data && chown 10001 /data
ENV VITACRAFT_DATA=/data
RUN python -m vitacraft.gallery
USER 10001
CMD ["uvicorn", "vitacraft.api:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
COPY --from=frontend /ui/frontend-notices.txt .
COPY THIRD_PARTY_NOTICES.md .
LABEL org.opencontainers.image.title="VitaCraft" org.opencontainers.image.version="0.1.0-rc.2"
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 CMD ["python", "-c", "from urllib.request import urlopen;urlopen('http://127.0.0.1:8080/api/health',timeout=3)"]
