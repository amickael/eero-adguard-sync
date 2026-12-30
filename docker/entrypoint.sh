#!/bin/sh
#
# Container entry-point for eero-dns-sync.
#
# Decides *how* to run based on EAG_MODE (loop | once | cron):
#
#   loop  (default)  Run `eero-sync run` forever, syncing every EAG_INTERVAL
#                    seconds. This is what a long-lived unRAID / docker daemon
#                    container wants. No cron required.
#   once              Run a single sync pass and exit. Useful for one-off
#                    `docker run` invocations and CI smoke tests.
#   cron              Install a crontab entry (EAG_CRON_SCHEDULE) that fires
#                    ./sync.sh, then run the cron daemon in the foreground. Use
#                    this only when a real scheduled daemon is desired instead of
#                    the built-in loop.
#
# Every credential / backend selector is read from the EAG_* environment by the
# `run` command itself, so this script only orchestrates the mode -- it never
# needs to know the individual credentials.

set -eu

MODE="${EAG_MODE:-loop}"

case "$MODE" in
  loop)
    # `run` loops on EAG_INTERVAL (default 3600s) and keeps the container alive.
    exec eero-sync run
    ;;
  once)
    # A single sync pass, then exit.
    exec eero-sync run --once
    ;;
  cron)
    SCHEDULE="${EAG_CRON_SCHEDULE:-0 0 * * *}"
    # crond inherits the container's EAG_* environment, so sync.sh (a thin
    # wrapper around `eero-sync run --once`) sees every credential at fire time.
    ( crontab -l 2>/dev/null | grep -v -F './sync.sh' ; \
      echo "$SCHEDULE /usr/src/app/sync.sh" ) | crontab -
    echo "eero-sync: cron mode -- '$SCHEDULE /usr/src/app/sync.sh' installed; running crond"
    # Debian/Alpine ship `cron`/`crond`; prefer `cron`, fall back to `crond`.
    if command -v cron >/dev/null 2>&1; then
      exec /usr/sbin/cron -f
    fi
    exec /usr/sbin/crond -f
    ;;
  *)
    echo "eero-sync: unknown EAG_MODE '$MODE' (expected loop|once|cron)" >&2
    exit 1
    ;;
esac
