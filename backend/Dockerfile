FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# postgresql-client-16 (from PGDG) must match the postgres:16 server — the
# bookworm default is v15, and pg_dump refuses to dump a newer server.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates gnupg \
    && install -d /usr/share/postgresql-common/pgdg \
    && curl -fsSL -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc \
       https://www.postgresql.org/media/keys/ACCC4CF8.asc \
    && echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] http://apt.postgresql.org/pub/repos/apt bookworm-pgdg main" \
       > /etc/apt/sources.list.d/pgdg.list \
    && apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client-16 \
    texlive-base \
    texlive-luatex \
    texlive-lang-german \
    texlive-latex-extra \
    texlive-fonts-recommended \
    lmodern \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libharfbuzz-subset0 \
    locales \
    && sed -i '/de_DE.UTF-8/s/^# //' /etc/locale.gen \
    && locale-gen \
    && rm -rf /var/lib/apt/lists/*

ENV LANG=de_DE.UTF-8
ENV LC_ALL=de_DE.UTF-8

WORKDIR /backend

COPY backend/requirements.txt backend/constraints.txt ./
RUN pip install --no-cache-dir --retries 10 --timeout 60 -r requirements.txt -c constraints.txt

# Copy backend source (FastAPI app)
COPY backend/ /backend/

ENV PYTHONPATH=/backend

RUN useradd -m appuser \
    && mkdir -p /home/appuser/Zeugnisse \
    && chown -R appuser /backend /home/appuser/Zeugnisse
USER appuser

EXPOSE 8000

# --workers 1 is mandatory: routers/admin.py keeps export jobs in an in-memory
# dict, and the backup scheduler must run in a single process.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
