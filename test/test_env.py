"""Tests for environment-variable / .env configuration loading."""

import os

from eero_dns_sync.utils import apply_env_defaults, load_env


def test_apply_env_defaults_fills_missing_from_env(monkeypatch):
    monkeypatch.setenv("EAG_ADGUARD_HOST", "10.0.0.1")
    monkeypatch.setenv("EAG_ADGUARD_USER", "admin")
    monkeypatch.setenv("EAG_ADGUARD_PASS", "s3cret")
    monkeypatch.setenv("EAG_EERO_COOKIE", "cookie-value")
    host, user, password, cookie = apply_env_defaults(None, None, None, None)
    assert host == "10.0.0.1"
    assert user == "admin"
    assert password == "s3cret"
    assert cookie == "cookie-value"


def test_apply_env_defaults_flags_take_precedence(monkeypatch):
    # Explicit flags win over any environment value...
    monkeypatch.setenv("EAG_ADGUARD_HOST", "10.0.0.1")
    monkeypatch.setenv("EAG_ADGUARD_USER", "env-user")
    # ...and a flag that was not passed resolves to None only when the
    # variable is truly absent, so scrub anything inherited from the caller's
    # shell -- a shell that sourced the project's .env otherwise leaks the
    # real credentials into this assertion.
    monkeypatch.delenv("EAG_ADGUARD_PASS", raising=False)
    monkeypatch.delenv("EAG_EERO_COOKIE", raising=False)
    host, user, password, cookie = apply_env_defaults(
        "192.168.1.1", "flag-user", None, None
    )
    assert host == "192.168.1.1"
    assert user == "flag-user"
    assert password is None
    assert cookie is None


def test_load_env_reads_dotenv_file_without_overriding_existing(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("EAG_ADGUARD_HOST", "pre-existing")
    monkeypatch.delenv("EAG_ADGUARD_USER", raising=False)
    (tmp_path / ".env").write_text(
        "EAG_ADGUARD_HOST=from_file\nEAG_ADGUARD_USER=from_file\n"
    )
    monkeypatch.chdir(tmp_path)
    loaded = load_env()
    # A variable not already set in the environment is filled from the file...
    assert os.environ.get("EAG_ADGUARD_USER") == "from_file"
    # ...but a value already present in the real environment is never clobbered.
    assert os.environ.get("EAG_ADGUARD_HOST") == "pre-existing"
    # The parsed file contents are always returned, regardless of precedence.
    assert loaded.get("EAG_ADGUARD_USER") == "from_file"


def test_load_env_prefers_env_over_alias(tmp_path, monkeypatch):
    monkeypatch.delenv("EAG_ADGUARD_HOST", raising=False)
    (tmp_path / ".ENV").write_text("EAG_ADGUARD_HOST=from_alias\n")
    (tmp_path / ".env").write_text("EAG_ADGUARD_HOST=from_env\n")
    monkeypatch.chdir(tmp_path)
    load_env()
    assert os.environ.get("EAG_ADGUARD_HOST") == "from_env"


def test_load_env_missing_files_returns_empty(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert load_env() == {}
