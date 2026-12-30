"""Tests for the Pi-hole client's response-shape tolerance (v5 / v6 / v7).

Pi-hole has changed its client API shape across releases and the sync reads
whatever its server returns, so ``get_clients`` must extract the address from
the right field per release: v7 keeps the address in ``client`` (with ``id``
being a plain database row number), v6 encodes it in ``id`` with an
``ipv4:``/``ipv6:`` prefix, and older builds carried a bare ``ip``. Keying a
client by its row id made every already-known client look unknown, so each
sync re-created everything and reported an empty reconcile set.
"""

import pytest
import requests

from eero_dns_sync.client.pihole import PiHoleClient


class _FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"{self.status_code} Error")


class _FakeSession:
    """Serve one canned payload for every ``get``."""

    def __init__(self, payload):
        self._payload = payload

    def get(self, url, **kwargs):
        return _FakeResponse(self._payload)


class _FakeDeletingSession:
    """Serve one canned status code for every ``delete``, recording the URLs."""

    def __init__(self, status_code):
        self.status_code = status_code
        self.calls = []

    def delete(self, url, **kwargs):
        self.calls.append(url)
        return _FakeResponse({}, status_code=self.status_code)


def _clients_from(payload, monkeypatch):
    client = PiHoleClient(server_ip="http://127.0.0.1:80")
    monkeypatch.setattr(client, "session", _FakeSession(payload))
    return client.get_clients()


def test_get_clients_reads_v7_client_field(monkeypatch):
    # Pi-hole v7: the address lives in ``client`` and ``id`` is a per-row
    # database id (an integer), which must never be mistaken for the address.
    devices = _clients_from(
        {
            "clients": [
                {
                    "id": 884,
                    "client": "192.0.2.1",
                    "name": "",
                    "comment": "MyPhone",
                    "groups": [0, 2],
                }
            ],
            "took": 0.1,
        },
        monkeypatch,
    )

    assert len(devices) == 1
    assert devices[0].ip == "192.0.2.1"
    assert devices[0].name == ""
    assert devices[0].groups == [0, 2]
    assert devices[0].params["id"] == 884


def test_get_clients_reads_v7_mac_keyed_row(monkeypatch):
    # v7 also keys clients by MAC; the address is the MAC itself and the
    # IP-keyed sync handler deliberately skips it.
    devices = _clients_from(
        {
            "clients": [
                {"id": 1, "client": "D0:46:0C:C5:44", "comment": "Laptop", "groups": [1]}
            ]
        },
        monkeypatch,
    )

    assert len(devices) == 1
    assert devices[0].ip == "D0:46:0C:C5:44"


def test_get_clients_strips_v6_id_prefix(monkeypatch):
    # Pi-hole v6: the address is encoded in ``id`` with an ipv4:/ipv6: prefix.
    devices = _clients_from(
        {"clients": [{"id": "ipv6:fd00::1", "comment": "v6", "groups": [0]}]},
        monkeypatch,
    )

    assert len(devices) == 1
    assert devices[0].ip == "fd00::1"


def test_get_clients_reads_legacy_ip_field(monkeypatch):
    devices = _clients_from(
        {"clients": [{"id": "ipv4:192.168.1.5", "ip": "192.168.1.5", "groups": [0]}]},
        monkeypatch,
    )

    assert len(devices) == 1
    assert devices[0].ip == "192.168.1.5"


def test_get_clients_skips_numeric_row_id(monkeypatch):
    # A bare numeric ``id`` is a database row number (the v7 shape without a
    # ``client`` field), never an address -- keying by it is what made every
    # known client look unknown and re-created it on every run.
    devices = _clients_from(
        {"clients": [{"id": 5, "comment": "row-only", "groups": [0]}]},
        monkeypatch,
    )

    assert devices == []


def test_remove_client_device_treats_404_as_already_deleted(monkeypatch):
    # Pi-hole's list reads can briefly lag its writes, so a sync computed from
    # a just-written snapshot may try to delete a client that is already gone.
    # A 404 is the desired end state, not a failure.
    client = PiHoleClient(server_ip="http://127.0.0.1:80")
    session = _FakeDeletingSession(404)
    monkeypatch.setattr(client, "session", session)

    assert client.remove_client_device("192.0.2.99") == {"ip": "192.0.2.99"}
    assert session.calls == ["api/clients/192.0.2.99"]


def test_remove_client_device_raises_on_other_errors(monkeypatch):
    # Only "already gone" is tolerated; real server errors still surface.
    client = PiHoleClient(server_ip="http://127.0.0.1:80")
    monkeypatch.setattr(client, "session", _FakeDeletingSession(500))

    with pytest.raises(requests.exceptions.HTTPError):
        client.remove_client_device("192.0.2.99")
