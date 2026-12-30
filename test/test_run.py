"""Tests for the `run` loop command: interval parsing, target selection, EAG_MODE.

These exercise the pieces the Docker / unRAID entry-point relies on: a
human-friendly interval dial, a target selector that degrades gracefully on a
typo, and the `--once` / EAG_MODE=once one-shot path that lets a bare
`eero-sync run` finish instead of looping forever.
"""

import importlib

import pytest
from click.testing import CliRunner

from eero_dns_sync.commands.run import parse_interval, run
from eero_dns_sync.commands.sync import _normalise_target

# Patch through the genuine module objects, not the ``commands`` package
# re-exports. The package does ``from .run import run as run`` / ``from .sync
# import sync as sync``, so the bare ``import ... as run_mod`` form resolves the
# Click *command* objects, which have no ``run_sync`` / ``load_env`` attributes.
# ``import_module`` returns the genuine module, so the string-path-free patch
# below resolves the module rather than the shadowing command.
run_mod = importlib.import_module("eero_dns_sync.commands.run")


# --- parse_interval --------------------------------------------------------


@pytest.mark.parametrize(
    "value,expected",
    [
        (None, 3600.0),
        ("", 3600.0),
        ("   ", 3600.0),
        ("3600", 3600.0),
        ("30s", 30.0),
        ("15m", 900.0),
        ("2h", 7200.0),
        ("1d", 86400.0),
        # Unit suffixes are case-insensitive.
        ("15M", 900.0),
        ("2H", 7200.0),
        ("1D", 86400.0),
        # A bare zero is honoured (no interval default is applied).
        ("0", 0.0),
    ],
)
def test_parse_interval(value, expected):
    assert parse_interval(value) == expected


def test_parse_interval_custom_default(monkeypatch):
    # A missing / blank value yields whatever default the caller supplies.
    monkeypatch.delenv("EAG_INTERVAL", raising=False)
    assert parse_interval(None, default=60.0) == 60.0
    assert parse_interval("", default=60.0) == 60.0
    assert parse_interval("   ", default=60.0) == 60.0


@pytest.mark.parametrize(
    "value",
    ["abc", "15x", "30z", "1.5e", "m", "h", "1.2.3", "15m15s"],
)
def test_parse_interval_unparseable_returns_default(capsys, value):
    # A typo must degrade to the default rather than hang the container forever.
    result = parse_interval(value, default=123.0)
    assert result == 123.0
    # ...and it warns so the misconfiguration is visible in the logs.
    assert "Unparseable" in capsys.readouterr().out


# --- _normalise_target -----------------------------------------------------


@pytest.mark.parametrize(
    "target,expected",
    [
        (None, ["adguard"]),
        ("", ["adguard"]),
        ("   ", ["adguard"]),
        ("adguard", ["adguard"]),
        ("AdGuard", ["adguard"]),
        ("pihole", ["pihole"]),
        ("PiHole", ["pihole"]),
        ("both", ["adguard", "pihole"]),
        ("BOTH", ["adguard", "pihole"]),
        # Comma- and space-separated lists keep first-seen order.
        ("adguard,pihole", ["adguard", "pihole"]),
        ("pihole,adguard", ["pihole", "adguard"]),
        ("adguard pihole", ["adguard", "pihole"]),
        # Duplicates collapse, keeping the first occurrence.
        ("adguard, adguard, pihole", ["adguard", "pihole"]),
        ("adguard,foo,pihole", ["adguard", "pihole"]),
    ],
)
def test_normalise_target(target, expected):
    assert _normalise_target(target) == expected


def test_normalise_target_unknown_defaults_to_adguard(capsys):
    # A token naming no backend degrades to adguard (with a warning), so a typo in
    # EAG_TARGET never crashes a scheduled run.
    result = _normalise_target("does-not-exist")
    assert result == ["adguard"]
    captured = capsys.readouterr()
    assert "adguard" in captured.out.lower()


# --- run command -----------------------------------------------------------


def test_run_once_invokes_run_sync(monkeypatch):
    # The `run --once` path runs a single pass and returns -- no loop, no sleep.
    calls = []
    monkeypatch.setattr(run_mod, "run_sync", lambda **kwargs: calls.append(kwargs))
    monkeypatch.setattr(run_mod, "load_env", lambda: None)

    result = CliRunner().invoke(run, ["--once", "--target", "pihole"])
    assert result.exit_code == 0, result.output
    assert len(calls) == 1
    # run_sync resolves EAG_TARGET itself, so the flag value is passed straight
    # through, and assume_yes is always set so the loop runs unattended.
    assert calls[0]["target"] == "pihole"
    assert calls[0]["assume_yes"] is True


def test_run_mode_once_env_forces_single_pass(monkeypatch):
    # With no --once flag but EAG_MODE=once, the command still finishes in one
    # pass instead of looping (keeps a bare `eero-sync run` usable unattended).
    monkeypatch.setenv("EAG_MODE", "once")
    monkeypatch.delenv("EAG_INTERVAL", raising=False)
    passes = []
    monkeypatch.setattr(run_mod, "run_sync", lambda **kwargs: passes.append(kwargs))
    monkeypatch.setattr(run_mod, "load_env", lambda: None)

    result = CliRunner().invoke(run, [])
    assert result.exit_code == 0, result.output
    assert len(passes) == 1


def test_run_once_passes_delete_to_run_sync(monkeypatch):
    # `run --once --delete` forwards the prune flag into run_sync so a one-shot
    # container pass can remove clients that left the Eero DHCP list.
    calls = []
    monkeypatch.setattr(run_mod, "run_sync", lambda **kwargs: calls.append(kwargs))
    monkeypatch.setattr(run_mod, "load_env", lambda: None)

    result = CliRunner().invoke(run, ["--once", "--delete"])
    assert result.exit_code == 0, result.output
    assert len(calls) == 1
    assert calls[0]["delete"] is True
