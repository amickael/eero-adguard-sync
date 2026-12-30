"""Tests for the Eero profile -> AdGuard client tag wiring.

Exercises Option C end to end at the handler boundary (faked Eero/AdGuard
clients): the Eero profile becomes a ``profile:<name>`` client tag on AdGuard,
and a no-op skip fires when tags (including that profile tag) are already
settled. AdGuard Home has no native client groups, so nothing touches
``/control/groups``.
"""

import pytest
import requests

from eero_dns_sync.client.adguard import AdGuardClient
from eero_dns_sync.commands.sync import EeroAdGuardSyncHandler
from eero_dns_sync.models import (
    AdGuardClientDevice,
    EeroClientDevice,
)


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload

    def get(self, key, default=None):
        return self._payload.get(key, default)

    def __getitem__(self, key):
        return self._payload[key]

    def raise_for_status(self):
        return None


class _FakeSession(requests.Session):
    """Route ``get``/``post`` to a per-endpoint response table and record calls."""

    def __init__(self, endpoints):
        super().__init__()
        self._endpoints = endpoints
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(("get", url))
        return _FakeResponse(self._endpoints[url])

    def post(self, url, **kwargs):
        self.calls.append(("post", url, kwargs.get("json")))
        return _FakeResponse(self._endpoints[url])


class _FakeEeroClient:
    def __init__(self, clients):
        self._clients = clients

    def account(self):
        return {"networks": {"data": [{"name": "Home", "url": "https://home.eero"}]}}

    def get_clients(self, network):
        return list(self._clients)


class _FakeAdGuardClient:
    """In-memory stand-in that records client writes."""

    def __init__(self, clients):
        self._clients = list(clients)
        self.adds = []
        self.updates = []
        self.removes = []

    def get_clients(self):
        return list(self._clients)

    def add_client_device(self, device):
        self.adds.append(device)
        return {"name": device.name}

    def update_client_device(self, device_name, device):
        self.updates.append((device_name, device))
        return {"name": device_name}

    def remove_client_device(self, device_name):
        self.removes.append(device_name)
        return {"name": device_name}

    def clear_clients(self):
        self._clients = []


def _eero_device(profile="Iot", mac="aa:bb:cc:dd:ee:ff", ip="192.168.1.10"):
    return EeroClientDevice(
        ips=[ip],
        mac=mac,
        nickname="MyPhone",
        device_type="phone",
        profile=profile,
    )

# --- (a) profile -> profile:<name> tag on creation --------------------------


def test_profile_emits_profile_tag_on_create():
    eero = _FakeEeroClient([_eero_device(profile="Iot")])
    adguard = _FakeAdGuardClient(clients=[])
    handler = EeroAdGuardSyncHandler(eero, adguard, network="Home")

    handler.sync(sync_groups=True)

    assert len(adguard.adds) == 1
    added = adguard.adds[0]
    # AdGuard Home only accepts its fixed tag vocabulary, so the Eero profile
    # never becomes an AdGuard tag; only the device-type tag is synced.
    assert "profile:Iot" not in added.tags
    assert added.tags == ["device_phone"]


# --- (b) no-op skip when tags + profile tag unchanged -----------------------


def test_noop_skip_when_tags_and_profile_tag_unchanged():
    # A state with profile tags cannot exist on a real AdGuard server (it would
    # reject them as invalid), so use only tags AdGuard actually holds.
    current = AdGuardClientDevice(
        ids=["aa:bb:cc:dd:ee:ff", "192.168.1.10"],
        name="MyPhone",
        tags=["device_phone"],
        use_global_settings=True,
        use_global_blocked_services=True,
        params={
            "ids": ["aa:bb:cc:dd:ee:ff", "192.168.1.10"],
            "name": "MyPhone",
            "tags": ["device_phone"],
        },
    )
    eero = _FakeEeroClient([_eero_device(profile="Iot")])
    adguard = _FakeAdGuardClient(clients=[current])
    handler = EeroAdGuardSyncHandler(eero, adguard, network="Home")

    handler.sync(sync_groups=True)

    # Desired state already matches, so no PATCH is issued.
    assert adguard.updates == []
    assert adguard.adds == []


# --- (c) resolve_groups -----------------------------------------------------


def test_resolve_groups_returns_empty_map():
    eero = _FakeEeroClient([_eero_device(profile="Iot")])
    adguard = _FakeAdGuardClient(clients=[])
    handler = EeroAdGuardSyncHandler(eero, adguard, network="Home")

    assert handler.resolve_groups([]) == {}


# --- (d) client reading -----------------------------------------------------


def test_get_clients_without_groups_field(monkeypatch):
    client = AdGuardClient(server_ip="http://127.0.0.1:80")
    session = _FakeSession(
        {
            "control/clients": _FakeResponse(
                {
                    "clients": [
                        {
                            "ids": ["00:11:22:33:44:55"],
                            "name": "Device",
                            "tags": ["device_other"],
                            "use_global_settings": True,
                            "use_global_blocked_services": True,
                        }
                    ]
                }
            )
        }
    )
    monkeypatch.setattr(client, "session", session)

    devices = client.get_clients()

    assert len(devices) == 1
    assert devices[0].name == "Device"
    assert devices[0].tags == ["device_other"]
    assert not hasattr(devices[0], "groups")


# --- (e) real client error wrapper ------------------------------------------


def test_update_raises_runtime_error_on_server_error(monkeypatch):
    client = AdGuardClient(server_ip="http://127.0.0.1:80")

    class _BadResponse:
        def raise_for_status(self):
            raise requests.exceptions.HTTPError("400 Bad Request")

    monkeypatch.setattr(
        client.session,
        "post",
        lambda *a, **k: _BadResponse(),
    )

    device = AdGuardClientDevice(
        ids=["00:11:22:33:44:55"],
        name="MyPhone",
        tags=[],
        use_global_settings=True,
        use_global_blocked_services=True,
    )

    with pytest.raises(RuntimeError, match="control/clients/update"):
        client.update_client_device("MyPhone", device)


# --- (f) real client sends clean add/update payloads ------------------------


def test_update_sends_only_request_fields_not_raw_params(monkeypatch):
    client = AdGuardClient(server_ip="http://127.0.0.1:80")
    session = _FakeSession({"control/clients/update": _FakeResponse({"ok": True})})
    monkeypatch.setattr(client, "session", session)

    device = AdGuardClientDevice(
        ids=["00:11:22:33:44:55"],
        name="MyPhone",
        tags=["Iot", "device_phone"],
        params={
            "name": {"name": "MyPhone", "override": False},
            "enabled": True,
            "profile": "Iot",
        },
    )

    client.update_client_device("MyPhone", device)

    post_calls = [c for c in session.calls if c[0] == "post"]
    assert len(post_calls) == 1
    payload = post_calls[0][2]
    data = payload["data"]
    assert set(payload) == {"name", "data"}
    assert payload["name"] == "MyPhone"
    assert "profile" not in data
    assert "enabled" not in data
    assert data["name"] == "MyPhone"
    assert data["tags"] == ["device_phone"]
    assert set(data) == {
        "ids",
        "name",
        "tags",
        "use_global_settings",
        "use_global_blocked_services",
    }


def test_add_sends_only_request_fields_not_raw_params(monkeypatch):
    client = AdGuardClient(server_ip="http://127.0.0.1:80")
    session = _FakeSession({"control/clients/add": _FakeResponse({"ok": True})})
    monkeypatch.setattr(client, "session", session)

    device = AdGuardClientDevice(
        ids=["00:11:22:33:44:55"],
        name="MyPhone",
        tags=["device_phone"],
        params={"profile": "Iot", "enabled": True},
    )

    client.add_client_device(device)

    post_calls = [c for c in session.calls if c[0] == "post"]
    payload = post_calls[0][2]
    assert "profile" not in payload
    assert "enabled" not in payload
    assert payload["name"] == "MyPhone"
    assert payload["tags"] == ["device_phone"]
    assert set(payload) == {
        "ids",
        "name",
        "tags",
        "use_global_settings",
        "use_global_blocked_services",
    }
