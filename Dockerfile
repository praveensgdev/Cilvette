FROM ghcr.io/astral-sh/uv:0.13.8@sha256:5cc1805e2426484abca4ad46ea783bab281fdb225fd82d8ce6d66a81254bac85 AS uv
FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
COPY --from=uv /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends libpango-1.0-0=1.56.3-1 libpangoft2-1.0-0=1.56.3-1 fontconfig=2.15.0-2.3 libharfbuzz0b=10.2.0-1+deb13u1 libfreetype6=2.13.3+dfsg-1+deb13u2 fonts-liberation=1:2.1.5-3 fonts-crosextra-carlito=20230309-2 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-install-project
ENV SOURCE_DATE_EPOCH=1767225600 PATH="/app/.venv/bin:$PATH" HOME=/tmp FONTCONFIG_FILE=/app/fonts.conf PYTHONDONTWRITEBYTECODE=1
COPY fonts /app/fonts
COPY backend/vitacraft vitacraft
COPY backend/tests tests
COPY backend/fonts.conf .
USER 10001
ENTRYPOINT ["timeout","60"]
CMD ["python","-m","vitacraft.samples"]
