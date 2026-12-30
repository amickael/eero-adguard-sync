#!/bin/sh
#
# One-shot sync helper fired by the cron entry-point (EAG_MODE=cron).
#
# `eero-sync run --once` resolves every credential / backend selector from the
# EAG_* environment variables and performs exactly one sync pass, then exits.
# crond (started by entrypoint.sh) inherits the container's EAG_* environment, so
# no credentials need to be re-exported here. Any extra args are forwarded through
# to the CLI (e.g. a one-off `--target pihole`).

set -eu

exec eero-sync run --once "$@"
