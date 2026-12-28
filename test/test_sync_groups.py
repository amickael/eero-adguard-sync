"""Tests for the Eero profile -> AdGuard tag + native client-group wiring.

Exercises Option C end to end at the handler boundary (faked Eero/AdGuard
clients) plus the two client-level guarantees: the profile becomes a verbatim
tag *and* a group membership, a no-op skip fires when tags+groups are already
settled, group creation happens only for a missing name, and a groups-less
AdGuard response reads back as an empty group list rather than raising.
"""

import pytest
import requests

from eero_dns_sync.client.adguard import AdGuardClient
from eero_dns_sync.commands.sync import EeroAdGuardSyncHandler
from eero_dns_sync.models import (
    AdGuardClientDevice,
    EeroClientDevice,
)

# --- fakes -----------------------------------------------------------------


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload

    def __getitem__(self, key):
        return self._payload[key]

    def get(self, key, default=None):
        return self._payload.get(key, default)

    def raise_for_status(self):
        return None


class _FakeSession(requests.Session):
    """Route ``get``/``post`` to a per-endpoint response table and record calls.

    Subclasses :class:`requests.Session` so that overriding ``get``/``post``
    (rather than the inherited ``request``) actually wins the MRO dispatch -- the
    real ``BaseURLSession`` only overrides ``request`` and would otherwise be used
    instead of this fake.
    """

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
    """In-memory stand-in that records group creation and client writes.

    ``get_groups`` reflects the live registry (seeded groups + anything created
    this run), so a second ``resolve_groups`` call sees its own creations and
    never re-creates a name that now exists -- mirroring real AdGuard, which
    rejects a duplicate group name.
    """

    def __init__(self, clients, groups=None):
        self._clients = list(clients)
        self._registry = [dict(g) for g in (groups or [])]
        self.created_groups = []
        self.adds = []
        self.updates = []
        self.removes = []

    def get_groups(self):
        return [dict(g) for g in self._registry]

    def create_group(self, name, comment=""):
        highest = max((g["id"] for g in self._registry), default=0)
        created = {"id": highest + 1, "name": name, "comment": comment}
        self._registry.append(created)
        self.created_groups.append(created)
        return created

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


class _FakeErrorResponse:
    """Minimal response exposing just the ``status_code`` the handler reads.

    A real ``requests.Response`` can't be built with an arbitrary status across
    requests versions, and the handler only inspects ``status_code``, so a bare
    stand-in keeps the fake free of version-specific constructor quirks.
    """

    def __init__(self, status_code: int, text: str = ""):
        self.status_code = status_code
        self.text = text


def _http_error(status_code: int) -> "requests.exceptions.HTTPError":
    """Build an ``HTTPError`` carrying a fake response with the given status.

    The handler inspects ``e.response.status_code`` to distinguish a groups-less
    404 (skip) from a real server error (propagate), so the response must expose
    a ``status_code`` -- a bare exception would have none.
    """
    resp = _FakeErrorResponse(status_code, f"{status_code} error")
    return requests.exceptions.HTTPError(f"{status_code} Client Error", response=resp)


class _AdGuardNoGroupsClient(_FakeAdGuardClient):
    """AdGuard stand-in whose ``get_groups`` raises, as a groups-less build does.

    Mirrors an AdGuard build without the client-groups feature (``/control/groups``
    returns 404) or a non-404 server error, so the handler's group-resolution
    branch can be exercised without a live server.
    """

    def __init__(self, clients, status_code: int = 404):
        super().__init__(clients, groups=[])
        self._status_code = status_code

    def get_groups(self):
        raise _http_error(self._status_code)


# --- helpers ---------------------------------------------------------------


def _eero_device(profile="Iot", mac="aa:bb:cc:dd:ee:ff", ip="192.168.1.10"):
    return EeroClientDevice(
        ips=[ip],
        mac=mac,
        nickname="MyPhone",
        device_type="phone",
        profile=profile,
    )


def _adguard_device(mac="aa:bb:cc:dd:ee:ff", ip="192.168.1.10",
                    groups=None, tags=None, profile="Iot"):
    tags = list(tags or ["Iot", "device_phone"])
    groups = list(groups or [])
    return AdGuardClientDevice(
        ids=[mac, ip],
        name="MyPhone",
        tags=tags,
        groups=groups,
        params={
            "ids": [mac, ip],
            "name": "MyPhone",
            "tags": tags,
            "groups": groups,
            "profile": profile,
        },
    )


# --- (a) profile -> tag + group -------------------------------------------


def test_profile_emits_tag_and_creates_group():
    eero = _FakeEeroClient([_eero_device(profile="Iot")])
    adguard = _FakeAdGuardClient(clients=[], groups=[])
    handler = EeroAdGuardSyncHandler(eero, adguard, network="Home")

    handler.sync(sync_groups=True)

    # The device was created (not updated) since AdGuard started empty.
    assert len(adguard.adds) == 1
    added = adguard.adds[0]
    # The profile becomes a verbatim tag...
    assert "Iot" in added.tags
    # ...and a native group membership.
    assert "Iot" in [g["name"] for g in adguard.created_groups]
    group_id = next(g["id"] for g in adguard.created_groups if g["name"] == "Iot")
    assert group_id in added.groups


# --- (b) no-op skip when tags + groups unchanged --------------------------


def test_noop_skip_when_tags_and_groups_unchanged():
    eero = _FakeEeroClient([_eero_device(profile="Iot")])
    adguard = _FakeAdGuardClient(
        clients=[_adguard_device(groups=[10], tags=["Iot", "device_phone"])],
        groups=[{"id": 10, "name": "Iot", "comment": ""}],
    )
    handler = EeroAdGuardSyncHandler(eero, adguard, network="Home")

    handler.sync(sync_groups=True)

    # Tags already match and the profile's group id (10) is already assigned,
    # so the desired state equals the current one and no PATCH is issued.
    assert adguard.updates == []
    assert adguard.adds == []
    # The group already existed, so it is never (re)created.
    assert adguard.created_groups == []


# --- (c) create_group only when the name is absent -------------------------


def test_group_created_only_when_absent():
    eero = _FakeEeroClient(
        [
            _eero_device(profile="Iot", mac="aa:bb:cc:dd:ee:01", ip="192.168.1.10"),
            _eero_device(profile="Media", mac="aa:bb:cc:dd:ee:02", ip="192.168.1.11"),
        ]
    )
    # "Iot" already exists; "Media" does not.
    adguard = _FakeAdGuardClient(
        clients=[],
        groups=[{"id": 5, "name": "Iot", "comment": ""}],
    )
    handler = EeroAdGuardSyncHandler(eero, adguard, network="Home")

    handler.sync(sync_groups=True)

    created_names = [g["name"] for g in adguard.created_groups]
    assert created_names == ["Media"]
    # The pre-existing "Iot" group (id 5) is reused, not recreated. MAC ids are
    # normalised to upper-case/hyphen form, so look up by the normalised mac.
    iot_add = next(d for d in adguard.adds if "AA-BB-CC-DD-EE-01" in d.ids)
    assert 5 in iot_add.groups


# --- (d) resilient read when the groups key is absent ---------------------


def test_get_clients_resilient_to_missing_groups(monkeypatch):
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
    # Replace the real session so ``BaseURLSession.request`` -> ``urljoin`` is
    # bypassed and our fake handles the call directly.
    monkeypatch.setattr(client, "session", session)

    devices = client.get_clients()

    assert len(devices) == 1
    # No "groups" key in the response -> empty list rather than a KeyError.
    assert devices[0].groups == []


# --- model + resolution unit checks ---------------------------------------


def test_profile_roundtrips_through_dhcp_client():
    device = _eero_device(profile="Iot")
    dhcp = device.to_dhcp_client()
    assert dhcp.profile == "Iot"
    assert "Iot" in device.resolved_tags


def test_resolve_groups_stamps_dhcp_clients_and_dedups():
    eero = _FakeEeroClient([_eero_device(profile="Iot")])
    adguard = _FakeAdGuardClient(clients=[], groups=[])
    handler = EeroAdGuardSyncHandler(eero, adguard, network="Home")

    dhcp = _eero_device(profile="Iot").to_dhcp_client()
    group_map = handler.resolve_groups([dhcp])

    assert group_map == {"Iot": group_map["Iot"]}
    assert dhcp.groups == [group_map["Iot"]]
    # A second resolution reuses the id instead of creating a duplicate group.
    handler.resolve_groups([dhcp])
    assert len(adguard.created_groups) == 1
    assert dhcp.groups == [group_map["Iot"]]


# --- (e) groups-less AdGuard skips group sync on a 404 ---------------------


def test_group_sync_skips_when_adguard_has_no_groups_endpoint():
    eero = _FakeEeroClient([_eero_device(profile="Iot")])
    adguard = _AdGuardNoGroupsClient(clients=[], status_code=404)
    handler = EeroAdGuardSyncHandler(eero, adguard, network="Home")

    handler.sync(sync_groups=True)

    # A 404 on /control/groups means group sync is unavailable, not a failure:
    # the sync still completes and the device is still created...
    assert len(adguard.adds) == 1
    added = adguard.adds[0]
    # ...with the profile preserved as a tag/label (the labels path)...
    assert "Iot" in added.tags
    # ...so nothing is created as a group and no group id is stamped on the device.
    assert adguard.created_groups == []
    assert added.groups == []


def test_group_sync_propagates_non_404_error():
    eero = _FakeEeroClient([_eero_device(profile="Iot")])
    adguard = _AdGuardNoGroupsClient(clients=[], status_code=500)
    handler = EeroAdGuardSyncHandler(eero, adguard, network="Home")

    # A non-404 status is a genuine server error and must not be swallowed.
    with pytest.raises(requests.exceptions.HTTPError):
        handler.sync(sync_groups=True)


# --- (f) real client sends a clean add/update payload, no raw blob --------
#
# These exercise the genuine ``AdGuardClient`` (with a fake session) to lock in
# the fix for the ``/control/clients/update`` 400: the ``data`` body must carry
# only the fields AdGuard's request schema accepts, never the raw object read
# back from ``/control/clients`` (a nested ``name`` object plus
# version-specific keys that make the server reject the body).


def test_update_sends_only_request_fields_not_raw_params(monkeypatch):
    client = AdGuardClient(server_ip="http://127.0.0.1:80")
    session = _FakeSession({"control/clients/update": _FakeResponse({"ok": True})})
    monkeypatch.setattr(client, "session", session)

    # As a real read-back from /control/clients would: the raw object nests
    # ``name`` and carries keys AdGuard never accepts on a write.
    device = AdGuardClientDevice(
        ids=["00:11:22:33:44:55"],
        name="MyPhone",
        tags=["Iot", "device_phone"],
        groups=[10],
        params={
            "ids": ["00:11:22:33:44:55"],
            "name": {"name": "MyPhone", "override": False},
            "tags": ["Iot", "device_phone"],
            "groups": [10],
            "use_global_settings": True,
            "use_global_blocked_services": True,
            "enabled": True,
            "profile": "Iot",
        },
    )

    client.update_client_device("MyPhone", device)

    post_calls = [c for c in session.calls if c[0] == "post"]
    payload = post_calls[-1][2]
    data = payload["data"]
    # The raw-object-only keys must NOT be forwarded into the payload.
    assert "profile" not in data
    assert "enabled" not in data
    # ``name`` must be the flat string, not the nested read-back object.
    assert data["name"] == "MyPhone"
    # The desired state we merged in must still be present.
    assert data["tags"] == ["Iot", "device_phone"]
    assert data["groups"] == [10]
    assert set(data) == {
        "ids",
        "name",
        "tags",
        "groups",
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
        groups=[10],
        params={"profile": "Iot", "enabled": True},
    )

    client.add_client_device(device)

    post_calls = [c for c in session.calls if c[0] == "post"]
    payload = post_calls[-1][2]
    assert "profile" not in payload
    assert "params" not in payload
    assert "enabled" not in payload
    assert payload["name"] == "MyPhone"
    assert payload["groups"] == [10]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__]))
