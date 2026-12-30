# syntax=docker/dockerfile:1
#
# Canonical image for eero-dns-sync. Builds the application straight from the
# repository source so the container always matches this repo (including the new
# multi-backend selector and the scheduled "run" loop). Build context MUST be the
# repository root so `COPY . .` can see the package and `requirements.lock`.
#
#     docker build -t eero-dns-sync .
#     docker run --rm -e EAG_EERO_COOKIE=... -e EAG_ADGUARD_HOST=http://192.168.1.100 \
#                -e EAG_ADGUARD_USER=admin -e EAG_ADGUARD_PASS=secret eero-dns-sync
#
# The image defaults to a long-running loop (`EAG_MODE=loop`) that syncs every
# `EAG_INTERVAL` seconds -- ideal for unRAID / a docker daemon. See unraid/ and
# the README for the full variable list.

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# cron is only needed for `EAG_MODE=cron`; install it so that mode works out of
# the box. The default mode is `loop`, which needs no cron at all.
RUN apt-get update \
    && apt-get install -y --no-install-recommends cron \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /usr/src/app

# Install the pinned runtime dependencies first for better layer caching.
# requirements.lock is compiled from pyproject.toml by `make lock`.
COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock

# Install the application itself from source. --no-deps keeps the exact
# versions pinned by the lock above instead of re-resolving against the
# lower-bound constraints in pyproject.toml.
COPY . .
RUN pip install --no-cache-dir --no-deps .

# Container entry-point + one-shot helper used by the cron mode.
COPY docker/entrypoint.sh /usr/src/app/entrypoint.sh
COPY docker/sync.sh /usr/src/app/sync.sh
RUN chmod +x /usr/src/app/entrypoint.sh /usr/src/app/sync.sh

# Runtime configuration (override any of these with `-e` at `docker run` time).
#   EAG_MODE      loop | once | cron   (default: loop)
#   EAG_INTERVAL  how often the loop runs, e.g. 15m/2h/3600 (default: 3600s)
#   EAG_TARGET    adguard | pihole | both  (default: adguard)
#   EAG_CRON_SCHEDULE  cron expression for EAG_MODE=cron (default: 0 0 * * *)
ENV EAG_MODE=loop \
    EAG_INTERVAL=3600 \
    EAG_TARGET=adguard \
    EAG_CRON_SCHEDULE="0 0 * * *"

ENTRYPOINT ["/usr/src/app/entrypoint.sh"]
CMD ["run"]
