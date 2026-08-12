# NetScope backend: FastAPI + nmap.
#
# nmap is installed inside the image so a user never has to set it up on the
# host — `docker compose up --build` is the whole install on Windows, macOS
# and Linux.

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# nmap-common carries the service-probe and OS-fingerprint databases; without
# it, -sV returns almost nothing useful.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        nmap \
        nmap-common \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./

# Run as a non-root user. This is why NETSCOPE_ENABLE_PRIVILEGED_SCANS defaults
# to false: SYN, UDP and OS-detection scans need CAP_NET_RAW, which this user
# does not have. See docker-compose.yml for how to opt in on Linux.
RUN useradd --create-home --uid 10001 netscope \
    && mkdir -p /app/data \
    && chown -R netscope:netscope /app
USER netscope

ENV NETSCOPE_DATABASE_URL=sqlite:////app/data/netscope.db

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status==200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
