from __future__ import annotations

import os

from dotenv import dotenv_values

# Environment variable names used to configure a sync run. They intentionally
# match the variables consumed by the Docker image (see docker/sync.sh) so the
# same credentials work both locally and inside the container.
ENV_ADGUARD_HOST = "EAG_ADGUARD_HOST"
ENV_ADGUARD_USER = "EAG_ADGUARD_USER"
ENV_ADGUARD_PASS = "EAG_ADGUARD_PASS"
ENV_EERO_COOKIE = "EAG_EERO_COOKIE"

# Multi-backend selectors and the "how often to run" dial. Resolved directly via
# ``os.environ`` by the ``sync`` / ``run`` commands (kept as string literals,
# mirroring how ``EAG_NETWORK`` is read) rather than funneled through
# ``apply_env_defaults`` so that helper stays a focused 4-tuple.
ENV_TARGET = "EAG_TARGET"  # "adguard" | "pihole" | "both"
ENV_INTERVAL = "EAG_INTERVAL"  # e.g. "15m"; see commands.run.parse_interval
ENV_CRON_SCHEDULE = "EAG_CRON_SCHEDULE"  # cron syntax for the crond entry-point
ENV_NETWORK = "EAG_NETWORK"
ENV_PIHOLE_HOST = "EAG_PIHOLE_HOST"
ENV_PIHOLE_AUTH = "EAG_PIHOLE_AUTH"  # Pi-hole Web interface API token (preferred)
ENV_PIHOLE_PASS = "EAG_PIHOLE_PASS"  # Pi-hole Web UI password (fallback to a token)

# Container-orchestration knobs consumed by docker/entrypoint.sh (not by the CLI):
# they select *how* the long-lived container runs. Kept here so every EAG_* name
# lives in one module; the entry-point -- not the Python side -- acts on these.
#   EAG_MODE          loop | once | cron   (default: loop, see entrypoint.sh)
#   EAG_SYNC_FLAGS    legacy extra flags for the old `sync` cron entry-point;
#                    retained only so an existing crontab keeps working if the
#                    image is rolled back.
ENV_MODE = "EAG_MODE"
ENV_SYNC_FLAGS = "EAG_SYNC_FLAGS"

# dotenv candidate filenames, in order of precedence. The standard ``.env``
# name is loaded first so it wins over the ``.ENV`` alias on conflict.
_ENV_FILE_CANDIDATES = (".env", ".ENV")


def load_env() -> dict[str, str | None]:
    """Populate ``os.environ`` from a local dotenv file, if one exists.

    Values are read from ``.env`` then ``.ENV`` in the current working
    directory. A variable already present in the real environment (e.g. one
    exported in the shell or injected by a container runtime) is never
    overwritten, so such values and CLI flags always win over file values.
    Returns the mapping of values parsed from the file(s).
    """
    found: dict[str, str | None] = {}
    for candidate in _ENV_FILE_CANDIDATES:
        path = os.path.join(os.getcwd(), candidate)
        values = dotenv_values(path)
        if not values:
            continue
        found.update(values)
        for key, value in values.items():
            if value is not None:
                os.environ.setdefault(key, value)
    return found


def apply_env_defaults(
    host: str | None,
    user: str | None,
    password: str | None,
    cookie: str | None,
) -> tuple[str | None, str | None, str | None, str | None]:
    """Fill any missing configuration from the environment.

    Only values that are still empty are filled, so an explicitly provided
    value (for example a CLI flag) always takes precedence over an environment
    variable. This is the resolution step used by the ``sync`` command.
    """
    host = host or os.environ.get(ENV_ADGUARD_HOST)
    user = user or os.environ.get(ENV_ADGUARD_USER)
    password = password or os.environ.get(ENV_ADGUARD_PASS)
    cookie = cookie or os.environ.get(ENV_EERO_COOKIE)
    return host, user, password, cookie
