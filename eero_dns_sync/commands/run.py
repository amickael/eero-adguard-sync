from __future__ import annotations

import os
import time
from timeit import default_timer as timer

import click

from eero_dns_sync.commands.sync import run_sync
from eero_dns_sync.utils import load_env


def parse_interval(value: str | None, default: float = 3600.0) -> float:
    """Parse a human-friendly interval into seconds.

    Accepts a bare number of seconds (``3600``), or a number with a unit
    suffix -- ``30s``, ``15m``, ``2h``, ``1d`` (``d`` = 86400s). A blank or
    missing value yields ``default``. Anything unparseable yields ``default`` and
    is warned about so a typo cannot hang the container forever.
    """
    if value is None or not str(value).strip():
        return default
    text = str(value).strip().lower()
    multipliers = {"s": 1.0, "m": 60.0, "h": 3600.0, "d": 86400.0}
    if text[-1] in multipliers:
        try:
            return float(text[:-1]) * multipliers[text[-1]]
        except ValueError:
            click.secho(f"Unparseable interval '{value}', using default {default}s", fg="yellow")
            return default
    try:
        return float(text)
    except ValueError:
        click.secho(f"Unparseable interval '{value}', using default {default}s", fg="yellow")
        return default


@click.command()
@click.option(
    "--target",
    "target",
    type=str,
    default=None,
    help="DNS backend(s) to sync: 'adguard' (default), 'pihole', or 'both'. Also EAG_TARGET.",
)
@click.option(
    "--interval",
    "interval",
    type=str,
    default=None,
    help="How often to run, e.g. 30s, 15m, 2h, 1d, or bare seconds. Also EAG_INTERVAL.",
)
@click.option(
    "--once",
    is_flag=True,
    default=False,
    help="Run a single sync and exit instead of looping.",
)
@click.option(
    "--delete",
    "-d",
    is_flag=True,
    default=False,
    help="Delete clients not in the Eero DHCP list on every pass. Also EAG_DELETE.",
)
def run(
    target: str | None = None,
    interval: str | None = None,
    once: bool = False,
    delete: bool = False,
):
    """Loop the sync on an interval (the container / unRAID entry-point).

    Resolves the full configuration from environment variables (the same
    ``EAG_*`` names as the ``sync`` command) and runs it, repeating every
    ``--interval`` / ``EAG_INTERVAL`` seconds. This is what the Docker and
    unRAID images run by default so a long-lived container keeps the Eero list in
    sync. Pass ``--once`` to run a single pass and exit, and ``--delete`` (or
    ``EAG_DELETE=true``) to also prune clients that left the Eero DHCP list.
    """
    load_env()
    # EAG_INTERVAL drives "how often to run"; fall back to a sensible 1-hour
    # default so a container with no interval set is still useful.
    seconds = parse_interval(interval or os.environ.get("EAG_INTERVAL"), default=3600.0)

    # EAG_MODE is primarily a container-orchestration knob consumed by
    # docker/entrypoint.sh, but honouring "once" here keeps a bare `eero-sync run`
    # usable unattended (e.g. from cron or a one-shot `docker run`). "loop" / "cron"
    # are left to the entry-point; "cron" is never a loop on its own.
    if not once and os.environ.get("EAG_MODE", "").strip().lower() == "once":
        once = True

    def _pass() -> None:
        start = timer()
        # run_sync resolves every EAG_* credential from the environment itself,
        # so an unattended container needs no flags beyond target/interval.
        run_sync(target=target, delete=delete, assume_yes=True)
        click.echo(
            f"Pass complete in {round(timer() - start, 2)}s; "
            f"next run in {seconds}s"
        )

    click.echo(f"eero-sync 'run' target={target} interval={seconds}s once={once}")
    if once:
        _pass()
        return
    while True:
        try:
            _pass()
        except Exception as exc:  # noqa: BLE001 - keep the loop alive on one bad pass
            click.secho(f"Sync pass failed: {exc}", fg="red")
        time.sleep(seconds)
