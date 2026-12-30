"""Tests for env-var resolution in ``run_sync`` and the Pi-hole sync path.

These cover the two guarantees the Docker / unRAID image depends on:

* an unattended container supplies configuration *only* through ``EAG_*``
  environment variables, and ``run_sync`` resolves every backend credential /
  selector from the environment when no CLI argument was given; and
* the Pi-hole backend is driven the same way as AdGuard -- resolve a profile into
  a native group, create the client, and skip a no-op -- so a target of
  ``both`` works even when only one backend is configured.
"""

import importlib

import pytest

from eero_dns_sync.commands.sync import EeroPiHoleSyncHandler, run_sync

# Patch through the genuine module object, not the ``eero_dns_sync.commands``
# package re-export. The package does ``from .sync import sync as sync``, so a bare
# ``import ... as syncmod`` would resolve the Click *command* (which has no
# ``EeroClient`` attribute); ``import_module`` returns the real module that
# ``run_sync``'s global lookups bind to.
syncmod = importlib.import_module("eero_dns_sync.commands.sync")


# --- shared fakes ----------------------------------------------------------


class _FakeEeroClient:
    """A no-login Eero stand-in so ``_authenticate_eero`` never prompts."""

    def __init__(self, cookie=None):
        self.cookie = cookie

    def needs_login(self) -> bool:
        return False

    def account(self):
        return {"networks": {"data": [{"name": "Home", "url": "https://home.eero"}]}}


class _FakeAdguardClient:
    """Records the host ``run_sync`` resolves from ``EAG_ADGUARD_HOST``.

    A class (rather than a ``lambda host: <fixed>`` factory) is used
    deliberately: the lambda form does not forward the resolved host argument
    under CPython 3.12, so the constructed instance kept its ``host=None`` seed
    and the assertions could not observe the value the sync actually used.
    """

    def __init__(self, host):
        self.host = host
        self.creds = None

    def authenticate(self, creds):
        self.creds = creds


class _RecordingAdguardHandler:
    def __init__(self, eero, adguard, network=None):
        self.eero = eero
        self.adguard = adguard
        self.network = network

    def sync(self, *args, **kwargs):
        return None


def _patch_eero_and_adguard(monkeypatch, sink):
    """Route Eero/AdGuard construction in ``run_sync`` to the recording fakes.

    ``run_sync`` resolves these names on its own module namespace, so we patch
    the module-level lookups the sync actually performs. Any
    :class:`_FakeAdguardClient` the sync builds is appended to ``sink`` so a
    caller can assert on the resolved host/credentials. A *class-form* factory is
    used on purpose: a ``lambda host: <fixed>`` does not forward the resolved
    ``host`` argument under CPython 3.12, so a class factory (mirroring
    ``test_sync_groups``) is what reliably records what the sync used.
    """
    monkeypatch.setattr(syncmod, "EeroClient", lambda cookie=None: _FakeEeroClient(cookie))

    def adguard_factory(host):
        client = _FakeAdguardClient(host)
        sink.append(client)
        return client

    monkeypatch.setattr(syncmod, "AdGuardClient", adguard_factory)

    def handler_factory(eero, adguard, network=None):
        return _RecordingAdguardHandler(eero, adguard, network=network)

    monkeypatch.setattr(syncmod, "EeroAdGuardSyncHandler", handler_factory)


# --- env resolution --------------------------------------------------------


def test_run_sync_resolves_adguard_credentials_from_env(monkeypatch):
    monkeypatch.setenv("EAG_EERO_COOKIE", "cookie-value")
    monkeypatch.setenv("EAG_ADGUARD_HOST", "http://10.0.0.1")
    monkeypatch.setenv("EAG_ADGUARD_USER", "admin")
    monkeypatch.setenv("EAG_ADGUARD_PASS", "s3cret")
    monkeypatch.setenv("EAG_NETWORK", "Home")
    monkeypatch.delenv("EAG_TARGET", raising=False)
    monkeypatch.delenv("EAG_PIHOLE_HOST", raising=False)

    built = []
    _patch_eero_and_adguard(monkeypatch, built)

    # No backend args at all -- everything must come from EAG_* environment vars.
    run_sync(assume_yes=True)

    # The AdGuard client was constructed with the host/creds resolved from env.
    assert built, "AdGuard client was never built"
    adguard = built[-1]
    assert adguard.host == "http://10.0.0.1"
    assert adguard.creds.name == "admin"
    assert adguard.creds.password == "s3cret"


def test_run_sync_explicit_arg_wins_over_env(monkeypatch):
    # An explicit argument (as the `sync` CLI passes) takes precedence over the
    # environment -- the resolution step only fills *missing* values.
    monkeypatch.setenv("EAG_EERO_COOKIE", "cookie-value")
    monkeypatch.setenv("EAG_ADGUARD_HOST", "http://env-host")
    monkeypatch.setenv("EAG_ADGUARD_USER", "env-user")
    monkeypatch.setenv("EAG_ADGUARD_PASS", "env-pass")
    monkeypatch.setenv("EAG_NETWORK", "Home")

    built = []
    _patch_eero_and_adguard(monkeypatch, built)

    run_sync(
        assume_yes=True,
        adguard_host="http://flag-host",
        adguard_user="flag-user",
        adguard_password="flag-pass",
    )

    assert built, "AdGuard client was never built"
    adguard = built[-1]
    assert adguard.host == "http://flag-host"
    assert adguard.creds.name == "flag-user"
    assert adguard.creds.password == "flag-pass"


def test_run_sync_skips_unconfigured_backend(monkeypatch, capsys):
    # target=both with only AdGuard configured must skip Pi-hole (warning, not a
    # crash) -- this is what makes `TARGET=both` safe on a single-backend setup.
    monkeypatch.setenv("EAG_EERO_COOKIE", "cookie-value")
    monkeypatch.setenv("EAG_ADGUARD_HOST", "http://10.0.0.1")
    monkeypatch.setenv("EAG_ADGUARD_USER", "admin")
    monkeypatch.setenv("EAG_ADGUARD_PASS", "secret")
    monkeypatch.setenv("EAG_NETWORK", "Home")
    monkeypatch.delenv("EAG_PIHOLE_HOST", raising=False)

    built = []
    _patch_eero_and_adguard(monkeypatch, built)
    # Ensure the Pi-hole client is never constructed for the skipped backend.
    monkeypatch.setattr(
        syncmod,
        "PiHoleClient",
        lambda *a, **k: pytest.fail("PiHoleClient should not be built when unconfigured"),
    )

    run_sync(target="both", assume_yes=True)

    assert built, "AdGuard client was never built"
    assert built[-1].host == "http://10.0.0.1"
    out = capsys.readouterr().out
    assert "Pi-hole not configured" in out


# --- Pi-hole sync path -----------------------------------------------------


class _FakePiHoleClient:
    """In-memory Pi-hole stand-in keyed by IP, recording the sync-relevant calls.

    ``get_clients`` / ``get_groups`` reflect the live registry (seeded + anything
    created this run), mirroring the real clients so a second resolution never
    re-creates what now exists.
    """

    def __init__(self, clients=None, groups=None):
        self._clients = list(clients or [])
        self._registry = [dict(g) for g in (groups or [])]
        self.created_groups = []
        self.adds = []
        self.updates = []
        self.removes = []
        self.cleared = False

    def get_clients(self):
        return list(self._clients)

    def get_groups(self):
        return [dict(g) for g in self._registry]

    def create_group(self, name, comment=""):
        highest = max((g["id"] for g in self._registry), default=0)
        created = {"id": highest + 1, "name": name}
        self._registry.append(created)
        self.created_groups.append(created)
        return created

    def add_client_device(self, device):
        self.adds.append(device)
        self._clients.append(device)
        # Return proper response format matching Pi-hole API expectations
        return {"ip": device.ip, "name": device.name or device.ip}

    def update_client_device(self, device_name, device):
        self.updates.append((device_name, device))
        # Return proper response format matching Pi-hole API expectations
        return {"ip": device.ip, "name": device.name or device.ip}

    def remove_client_device(self, device_ip):
        self.removes.append(device_ip)
        self._clients = [c for c in self._clients if c.ip != device_ip]
        # Return proper response format matching Pi-hole API expectations
        return {"ip": device_ip}

    def clear_clients(self):
        self.cleared = True
        self._clients = []


def _fake_eero_with_ip(ip="192.168.1.10", profile="Iot"):
    from eero_dns_sync.models import EeroClientDevice

    client = _FakeEeroClient()
    client._devices = [
        EeroClientDevice(
            ips=[ip],
            mac="aa:bb:cc:dd:ee:ff",
            nickname="MyPhone",
            device_type="phone",
            profile=profile,
        )
    ]
    client.get_clients = lambda network=None: list(client._devices)
    return client


def _fake_eero_with_ips(ips, profile="Iot"):
    """Like ``_fake_eero_with_ip`` but for a multi-homed device (IPv4 + IPv6)."""
    from eero_dns_sync.models import EeroClientDevice

    client = _FakeEeroClient()
    client._devices = [
        EeroClientDevice(
            ips=list(ips),
            mac="aa:bb:cc:dd:ee:ff",
            nickname="MyPhone",
            device_type="phone",
            profile=profile,
        )
    ]
    client.get_clients = lambda network=None: list(client._devices)
    return client


def _pihole_device(ip="192.168.1.10", groups=None, name="MyPhone"):
    from eero_dns_sync.models import PiHoleClientDevice

    return PiHoleClientDevice(
        ip=ip,
        name=name,
        groups=list(groups or []),
        params={"ip": ip, "name": name, "groups": list(groups or [])},
    )


def test_pihole_profile_emits_group_and_creates_client():
    eero = _fake_eero_with_ip()
    pihole = _FakePiHoleClient(clients=[], groups=[])
    handler = EeroPiHoleSyncHandler(eero, pihole, network="Home")

    handler.sync()

    # The Eero device is created on Pi-hole since it started empty...
    assert len(pihole.adds) == 1
    assert pihole.adds[0].ip == "192.168.1.10"
    # ...and its profile becomes a native group the client is enrolled in.
    created = [g["name"] for g in pihole.created_groups]
    assert created == ["Iot"]
    iot_id = next(g["id"] for g in pihole.created_groups if g["name"] == "Iot")
    assert iot_id in pihole.adds[0].groups


def test_pihole_noop_when_already_settled():
    eero = _fake_eero_with_ip()
    pihole = _FakePiHoleClient(
        clients=[_pihole_device(groups=[10])],
        groups=[{"id": 10, "name": "Iot"}],
    )
    handler = EeroPiHoleSyncHandler(eero, pihole, network="Home")

    handler.sync()

    # The group already exists and membership is unchanged, so nothing is written.
    assert pihole.adds == []
    assert pihole.updates == []
    assert pihole.created_groups == []


def test_pihole_delete_removes_orphan_client():
    # Pi-hole knows about an IP that has left the Eero DHCP list.
    eero = _fake_eero_with_ip(ip="192.168.1.10")
    pihole = _FakePiHoleClient(
        clients=[
            _pihole_device(ip="192.168.1.10"),
            _pihole_device(ip="192.168.1.99", name="Leftover"),
        ],
        groups=[],
    )
    handler = EeroPiHoleSyncHandler(eero, pihole, network="Home")

    handler.sync(delete=True)

    assert pihole.removes == ["192.168.1.99"]


def test_pihole_noop_when_default_group_reported(capsys):
    # Pi-hole reports every client as a member of its implicit default group
    # (id 0). The Eero-derived desired group set never contains 0, so the no-op
    # comparison must ignore it -- otherwise every settled client looks changed
    # and is re-written on every single sync.
    eero = _fake_eero_with_ip()
    pihole = _FakePiHoleClient(
        clients=[_pihole_device(groups=[0, 10])],
        groups=[{"id": 10, "name": "Iot"}],
    )
    handler = EeroPiHoleSyncHandler(eero, pihole, network="Home")

    handler.sync()

    assert pihole.adds == []
    assert pihole.updates == []
    assert pihole.created_groups == []
    # A skipped client must not log an "Updating ..." line, and the skip must
    # be visible so a quiet run is distinguishable from a forced update.
    out = capsys.readouterr().out
    assert "Updating Pi-hole client" not in out
    assert "Skipped 1 unchanged client(s)" in out


def test_pihole_update_fires_when_groups_actually_differ():
    # The client only carries the implicit default group (0) while the Eero
    # profile maps to group 10 -- a genuine difference the skip must not
    # swallow.
    eero = _fake_eero_with_ip()
    pihole = _FakePiHoleClient(
        clients=[_pihole_device(groups=[0])],
        groups=[{"id": 10, "name": "Iot"}],
    )
    handler = EeroPiHoleSyncHandler(eero, pihole, network="Home")

    handler.sync()

    assert len(pihole.updates) == 1
    updated_name, updated = pihole.updates[0]
    assert updated_name == "MyPhone"
    assert updated.ip == "192.168.1.10"
    assert 10 in updated.groups


def test_pihole_update_targets_the_ip_being_reconciled():
    # A multi-homed device (IPv4 + IPv6) has one Pi-hole client per interface
    # IP, so the update for a given IP must write to THAT IP. Without pinning
    # ``device.ip`` to the loop IP, ``from_dhcp_client`` left it on the device's
    # first interface and every IPv6 entry's update was silently written to
    # the IPv4 client -- the IPv6 group change then never stuck and was
    # re-attempted on every sync.
    eero = _fake_eero_with_ips(["192.168.1.10", "fd00::10"])
    pihole = _FakePiHoleClient(
        clients=[
            _pihole_device(ip="192.168.1.10", groups=[0]),
            _pihole_device(ip="fd00::10", groups=[0]),
        ],
        groups=[{"id": 10, "name": "Iot"}],
    )
    handler = EeroPiHoleSyncHandler(eero, pihole, network="Home")

    handler.sync()

    # Both entries genuinely differ (the "Iot" group is missing), so both are
    # updated -- and each update must target the IP it is reconciling.
    assert len(pihole.updates) == 2
    assert sorted(d.ip for _, d in pihole.updates) == ["192.168.1.10", "fd00::10"]
    assert all(10 in d.groups for _, d in pihole.updates)


def test_pihole_sync_leaves_non_ip_clients_alone():
    # Pi-hole v7 keys some clients by MAC (or hostname) rather than IP. Those
    # rows can never match a DHCP-lease IP and are often managed by hand, so
    # the sync must neither reconcile nor delete them.
    eero = _fake_eero_with_ip()
    pihole = _FakePiHoleClient(
        clients=[
            _pihole_device(ip="192.168.1.10", groups=[10]),
            _pihole_device(ip="D0:46:0C:C5:44", groups=[10], name="HandAdded"),
            _pihole_device(ip="192.168.1.99", name="Stale"),
        ],
        groups=[{"id": 10, "name": "Iot"}],
    )
    handler = EeroPiHoleSyncHandler(eero, pihole, network="Home")

    handler.sync(delete=True)

    # Only the stale IP-keyed row was deleted; the MAC-keyed row was neither
    # deleted nor updated, and the settled IP row produced no write either.
    assert pihole.removes == ["192.168.1.99"]
    assert pihole.updates == []
    assert pihole.adds == []


class _RecordingPiHoleHandler:
    """Records the arguments ``run_sync`` passes to ``handler.sync``."""

    def __init__(self, eero, pihole, network=None):
        self.eero = eero
        self.pihole = pihole
        self.network = network
        self.calls = []

    def sync(self, *args, **kwargs):
        self.calls.append((args, kwargs))


def test_run_sync_resolves_delete_flag_from_env(monkeypatch):
    # EAG_DELETE=true must reach the handler so an unattended container (which
    # runs `run`, not the interactive `sync` command) can prune clients that
    # left the Eero DHCP list.
    monkeypatch.setenv("EAG_EERO_COOKIE", "cookie-value")
    monkeypatch.setenv("EAG_PIHOLE_HOST", "http://10.0.0.2")
    monkeypatch.setenv("EAG_PIHOLE_AUTH", "token")
    monkeypatch.setenv("EAG_NETWORK", "Home")
    monkeypatch.setenv("EAG_DELETE", "true")
    monkeypatch.delenv("EAG_TARGET", raising=False)
    monkeypatch.delenv("EAG_ADGUARD_HOST", raising=False)

    monkeypatch.setattr(
        syncmod, "EeroClient", lambda cookie=None: _FakeEeroClient(cookie)
    )
    monkeypatch.setattr(syncmod, "PiHoleClient", lambda *a, **k: object())
    handlers = []

    def handler_factory(eero, pihole, network=None):
        handler = _RecordingPiHoleHandler(eero, pihole, network=network)
        handlers.append(handler)
        return handler

    monkeypatch.setattr(syncmod, "EeroPiHoleSyncHandler", handler_factory)

    run_sync(target="pihole", assume_yes=True)

    assert handlers, "Pi-hole handler was never built"
    args, _kwargs = handlers[0].calls[0]
    # run_sync passes delete positionally as the first argument.
    assert args[0] is True


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__]))

