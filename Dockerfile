# syntax=docker/dockerfile:1
#
# The API's image for the OVH server, built and shipped by Kamal (config/deploy.yml; _docs/deployment.md).
# Stage 1 compiles everything that needs compilers; stage 2 holds only what runs. punchnotes has no private package,
# so, unlike freethedesk, the build needs no GitHub token.

# Python 3.12, the version the lockfile is resolved with. Debian release pinned in the tag.
ARG PYTHON=3.12-slim-trixie

FROM python:${PYTHON} AS build
RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential pkg-config default-libmysqlclient-dev \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

FROM python:${PYTHON}
RUN apt-get update \
 && apt-get install -y --no-install-recommends libmariadb3 \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --uid 1000 --create-home app
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir --no-index /wheels/* && rm -rf /wheels
WORKDIR /app
COPY --chown=app:app . .
# Settings fail closed without their values. These placeholders exist for this one command and are not credentials;
# DEBUG stays off so the manifest is the one production reads (STORAGES in config/settings.py). No database is opened.
RUN DEBUG=false SECRET_KEY=collectstatic-only SERVER_BASE_URL=https://collectstatic.invalid \
    LOCAL_SERVER_URL=http://localhost:8000 LOCAL_FRONTEND_URL=http://localhost:3000 \
    DB_NAME=none DB_USER=none DB_PASSWORD=none DB_HOST=none DB_PORT=3306 \
    PIPELINE_API_KEY=collectstatic-only punchnotes_embedding_token=collectstatic-only \
    python manage.py collectstatic --noinput
# The folders the volumes mount over (config/deploy.yml), owned by `app`, so a new empty volume inherits that.
RUN mkdir -p /app/mediafiles /app/var/pipeline-data /app/var/pipeline-data-private \
 && chown app:app /app/mediafiles /app/var /app/var/pipeline-data /app/var/pipeline-data-private
USER app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
ENTRYPOINT ["/bin/sh", "/app/bin/docker-entrypoint"]
CMD ["gunicorn", "--config", "config/gunicorn_conf.py", "config.wsgi:application"]
