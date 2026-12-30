"""Shared test fixtures.

The CLI resolves all of its configuration from ``EAG_*`` environment
variables, and a developer shell that sourced the project's ``.env`` (or an
IDE / container session carrying the same variables) would leak the *real*
credentials into any test that assumes a variable is unset. The autouse
fixture below scrubs every ``EAG_*`` variable for the duration of each test
so the suite is hermetic; monkeypatch restores the original values on
teardown, so a test that needs a specific value just sets it itself.
"""

import os

import pytest


@pytest.fixture(autouse=True)
def _hermetic_eag_env(monkeypatch):
    """Remove real ``EAG_*`` variables inherited from the caller's shell."""
    for key in [k for k in os.environ if k.startswith("EAG_")]:
        monkeypatch.delenv(key, raising=False)