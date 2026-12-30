from __future__ import annotations

import json
import os
import sys
from timeit import default_timer as timer

import click
from requests import HTTPError

from eero_dns_sync.client import (
    AdGuardClient,
    EeroClient,
    PiHoleClient,
)
from eero_dns_sync.models import (
    PIHOLE_DEFAULT_GROUP,
    AdGuardClientDevice,
    AdGuardCredentialSet,
    DHCPClient,
    DHCPClientTable,
    DHCPClientTableDiff,
    PiHoleClientDevice,
    PiHoleCredentialSet,
)
from eero_dns_sync.utils import apply_env_defaults, load_env

NETWORK_SELECT_PROMPT = """Multiple Eero networks found, please select by ID

{network_options}

Network ID"""


def _merge_tags(*tag_lists: list[str]) -> list[str]:
    """Combine tag lists, preserving first-seen order and removing duplicates."""
    merged: list[str] = []
    seen: set[str] = set()
    for tags in tag_lists:
        for tag in tags:
            if tag and tag not in seen:
                seen.add(tag)
                merged.append(tag)
    return merged


def _normalise_tags(tags: list[str]) -> list[str]:
    """Normalise a tag list to a de-duplicated, sorted list for comparison."""
    return sorted({tag for tag in tags if tag})


def _normalise_ids(device: AdGuardClientDevice) -> list[str]:
    """Canonical form of a device's ``ids`` for the no-op signature.

    The diff keys devices on the *normalised* MAC, but ``from_dhcp_client`` emits
    an ``ids`` list whose MAC is already normalised while the live device keeps
    the raw string AdGuard returned. Comparing raw ``ids`` would treat an
    already-settled device as changed and issue a spurious PATCH. Re-deriving
    both sides through the same ``mac_address``/``ip_addresses`` normalisers (the
    same ones the diff uses to match devices) makes the comparison symmetric.
    """
    try:
        identifiers = [str(device.mac_address)]
        identifiers += [str(ip_interface) for ip_interface in device.ip_addresses]
        return sorted(set(identifiers))
    except ValueError:
        return sorted({str(i) for i in device.ids})


def _state_signature(device: AdGuardClientDevice) -> dict:
    """Return the serialisable PATCH payload with order-independent tags.

    ``tags`` are normalised to a canonical form so the no-op skip is robust to
    list ordering: a device whose membership is identical to what AdGuard
    already holds (only reordered) is not re-PATCHed.
    """
    signature = device.update_dict
    signature["tags"] = _normalise_tags(device.tags)
    # ``ids`` are normalised the same way on both sides so a MAC stored in
    # canonical form by AdGuard doesn't differ from the normalised form the
    # desired device carries -- the same normaliser the diff uses to match them.
    signature["ids"] = _normalise_ids(device)
    return signature


def _state_unchanged(
    desired: AdGuardClientDevice, current: AdGuardClientDevice
) -> bool:
    """Return True when the desired AdGuard state equals the current one.

    ``params`` is carried over from the current device, so the only fields that
    can change after a tag merge are ``tags``; ids and name are compared as
    well so the skip stays conservative.
    """
    return _state_signature(desired) == _state_signature(current)


class EeroAdGuardSyncHandler:
    def __init__(
        self,
        eero_client: EeroClient,
        adguard_client: AdGuardClient,
        network: str | None = None,
    ):
        self.eero_client = eero_client
        self.adguard_client = adguard_client
        self.__network = self.__prompt_network(network)

    @property
    def network(self) -> str:
        return self.__network

    def __prompt_network(self, network: str | None = None) -> str:
        network_list = self.eero_client.account()["networks"]["data"]
        network_count = len(network_list)
        if not network_list:
            raise click.ClickException("No Eero networks associated with this account")
        network_idx = 0
        # Q3 (network selection): allow a non-interactive selection via
        # ``--network`` / ``EAG_NETWORK`` so multi-network accounts work in
        # Docker, Cron, and the Makefile without an interactive prompt.
        if network is not None:
            selected = None
            for i, net in enumerate(network_list):
                if net["name"].lower() == network.lower() or str(i) == str(network):
                    selected = net
                    break
            if selected is None:
                raise click.ClickException(
                    f"Network '{network}' not found in Eero account"
                )
            click.echo(f"Selected network '{selected['name']}'")
            return selected["url"]
        if network_count > 1:
            network_options = "\n".join(
                [f"{i}: {network['name']}" for i, network in enumerate(network_list)]
            )
            choice = click.Choice([str(i) for i in range(network_count)])
            click.prompt(
                NETWORK_SELECT_PROMPT.format(network_options=network_options),
                type=choice,
                default=str(network_idx),
                show_choices=False,
            )
        net = network_list[network_idx]
        click.echo(f"Selected network '{net['name']}'")
        return net["url"]

    def create(
        self, diff: DHCPClientTableDiff, group_map: dict[str, int] | None = None
    ):
        group_map = group_map or {}
        if not diff.discovered:
            click.echo("No new clients found, skipped creation")
            return
        with click.progressbar(
            diff.discovered, label="Add new clients", show_pos=True
        ) as bar:
            duplicate_devices = []
            for eero_device in bar:
                new_device = AdGuardClientDevice.from_dhcp_client(eero_device)
                # Eero's profile (e.g. "Iot") cannot become an AdGuard tag: AdGuard
                # Home has no client groups and only accepts its fixed tag vocabulary
                # (see ALLOWED_TAGS). Sending ``profile:<name>`` tags triggers
                # HTTP 400 "invalid tag", so drop unknown tags before adding.
                new_device.tags = new_device.filter_tags
                try:
                    self.adguard_client.add_client_device(new_device)
                except HTTPError as e:
                    errors = [
                        "client already exists",
                        "another client uses the same id",
                    ]
                    if any(
                        error.lower() in e.response.text.lower() for error in errors
                    ):
                        duplicate_devices.append(
                            f"'{eero_device.nickname}' [{eero_device.mac_address}]"
                        )
                    else:
                        raise
            if duplicate_devices:
                for duplicate_device in duplicate_devices:
                    click.secho(
                        f"Skipped device, duplicate name in Eero network: {duplicate_device}",
                        fg="red",
                    )

    def update(
        self,
        diff: DHCPClientTableDiff,
        keep_tags: bool = True,
        skip_unchanged: bool = True,
        group_map: dict[str, int] | None = None,
    ):
        group_map = group_map or {}
        if not diff.associated:
            click.echo("No existing clients found, skipped update")
            return
        skipped = 0
        with click.progressbar(
            diff.associated, label="Update existing clients", show_pos=True
        ) as bar:
            for adguard_device, eero_device in bar:
                new_device = AdGuardClientDevice.from_dhcp_client(eero_device)
                new_device.params = adguard_device.instance.params
                # Q1a (keep-all-tags): when enabled, merge the user-assigned
                # AdGuard tags already stored on the device with the
                # Eero-derived tags instead of clobbering them. Without this the
                # single Eero ``standard_device_type`` tag would overwrite every
                # tag the user had assigned in the AdGuard UI.
                if keep_tags:
                    new_device.tags = _merge_tags(
                        adguard_device.tags, eero_device.tags
                    )
                # Eero's profile (e.g. "Iot") cannot become an AdGuard tag: AdGuard
                # Home has no client groups and only accepts its fixed tag
                # vocabulary (see ALLOWED_TAGS). Sending ``profile:<name>`` tags
                # triggers HTTP 400 "invalid tag", so drop every tag AdGuard does
                # not know about before PATCHing -- profile membership is
                # intentionally not stored on AdGuard clients.
                new_device.tags = new_device.filter_tags
                # Keep the carried-over ``params`` in lockstep with the top-level
                # fields: the no-op signature compares ``params`` on the current
                # device against the merged top-level fields on the desired one,
                # so an out-of-date ``params`` (e.g. stale ``tags``)
                # would force a spurious PATCH.
                new_device.params = {
                    **adguard_device.instance.params,
                    "tags": new_device.tags,
                }
                # Q2 (no-op-skip): avoid a PATCH when the device's desired
                # state is already identical to what AdGuard holds. ``params``
                # is carried over from the current device, so only the merged
                # tags can differ here.
                if skip_unchanged and _state_unchanged(
                    new_device, adguard_device.instance
                ):
                    skipped += 1
                    continue
                self.adguard_client.update_client_device(
                    adguard_device.nickname, new_device
                )
        if skip_unchanged and skipped:
            click.secho(
                f"Skipped {skipped} unchanged client(s), no PATCH needed",
                fg="cyan",
            )

    def delete(self, diff: DHCPClientTableDiff):
        if not diff.missing:
            click.echo("No removed clients found, skipped deletion")
            return
        with click.progressbar(
            diff.missing, label="Delete removed clients", show_pos=True
        ) as bar:
            for device in bar:
                self.adguard_client.remove_client_device(device.nickname)

    def resolve_groups(self, devices: list[DHCPClient]) -> dict[str, int]:
        """AdGuard Home has no native client groups (no ``/control/groups``
        endpoint exists) and its fixed client-tag vocabulary cannot represent
        an Eero profile either, so profile membership is simply not stored on
        AdGuard clients. This stub keeps the handler's shape (the Pi-hole
        handler has a real ``resolve_groups``) and always returns an empty map
        so every ``group_map`` lookup downstream is a harmless no-op.
        """
        return {}

    def sync(
        self,
        delete: bool = False,
        overwrite: bool = False,
        keep_tags: bool = True,
        skip_unchanged: bool = True,
        sync_groups: bool = True,
    ):
        if overwrite:
            self.adguard_client.clear_clients()

        eero_clients = []
        for client in self.eero_client.get_clients(self.__network):
            try:
                eero_clients.append(client.to_dhcp_client())
            except ValueError:
                click.secho(
                    f"Eero device missing MAC address, skipped device named '{client.nickname}'",
                    fg="red",
                )
        eero_table = DHCPClientTable(eero_clients)

        adguard_clients = []
        for client in self.adguard_client.get_clients():
            try:
                adguard_clients.append(client.to_dhcp_client())
            except ValueError:
                click.secho(
                    f"AdGuard device missing MAC address, skipped device named '{client.name}'",
                    fg="red",
                )
        adguard_table = DHCPClientTable(adguard_clients)

        dhcp_diff = adguard_table.compare(eero_table)
        # Q4 (sync groups): AdGuard has no client groups and its fixed tag
        # vocabulary cannot represent an Eero profile, so profile membership is
        # not synced to AdGuard at all. ``sync_groups`` stays a no-op for this
        # backend (the Pi-hole handler maps profiles onto native groups).
        group_map = {}
        if sync_groups:
            group_map = self.resolve_groups(eero_clients + adguard_clients)
        if not overwrite:
            self.update(
                dhcp_diff,
                keep_tags=keep_tags,
                skip_unchanged=skip_unchanged,
                group_map=group_map,
            )
        self.create(dhcp_diff, group_map=group_map)
        if delete:
            self.delete(dhcp_diff)


def _normalise_pihole_ip(device: PiHoleClientDevice) -> str | None:
    """Canonical string form of a Pi-hole client's key for the IP-keyed diff.

    Pi-hole returns the address as a raw string (``client`` / ``ip`` /
    prefixed ``id`` depending on the release); the Eero side keys on
    ``ipaddress``'s compressed form, so parse-and-compress here to make both
    sides comparable (e.g. an IPv6 address returned in expanded form still
    matches). ``None`` is returned for rows not keyed by a parseable IP --
    Pi-hole v7 also keys clients by MAC or hostname -- so callers can skip
    them: such rows can never match a DHCP lease and are often managed by
    hand, so the sync leaves them alone entirely.
    """
    try:
        return str(device.ip_address.compressed)
    except ValueError:
        return None


class EeroPiHoleSyncHandler:
    """Sync the Eero DHCP list onto a Pi-hole instance.

    Structurally parallel to :class:`EeroAdGuardSyncHandler` but adapted to
    Pi-hole's model: Pi-hole addresses clients by **IP** and has no tag system,
    so the only Eero-derived state that carries over is the resolved profile
    group membership. The diff is therefore keyed on IP rather than the
    MAC-keyed :class:`DHCPClientTable` (Pi-hole clients carry no MAC), which is
    why this handler computes its own IP-based diff instead of reusing the
    shared table.
    """

    def __init__(
        self,
        eero_client: EeroClient,
        pihole_client: PiHoleClient,
        network: str | None = None,
    ):
        self.eero_client = eero_client
        self.pihole_client = pihole_client
        self.__network = self.__prompt_network(network)

    @property
    def network(self) -> str:
        return self.__network

    def __prompt_network(self, network: str | None = None) -> str:
        # Identical network-selection logic to the AdGuard handler; both backends
        # sync the same Eero network so the behaviour must match.
        network_list = self.eero_client.account()["networks"]["data"]
        network_count = len(network_list)
        if not network_list:
            raise click.ClickException("No Eero networks associated with this account")
        network_idx = 0
        if network is not None:
            selected = None
            for i, net in enumerate(network_list):
                if net["name"].lower() == network.lower() or str(i) == str(network):
                    selected = net
                    break
            if selected is None:
                raise click.ClickException(
                    f"Network '{network}' not found in Eero account"
                )
            click.echo(f"Selected network '{selected['name']}'")
            return selected["url"]
        if network_count > 1:
            network_options = "\n".join(
                [f"{i}: {network['name']}" for i, network in enumerate(network_list)]
            )
            choice = click.Choice([str(i) for i in range(network_count)])
            click.prompt(
                NETWORK_SELECT_PROMPT.format(network_options=network_options),
                type=choice,
                default=str(network_idx),
                show_choices=False,
            )
        net = network_list[network_idx]
        click.echo(f"Selected network '{net['name']}'")
        return net["url"]

    def resolve_groups(self, devices: list[DHCPClient]) -> dict[str, int]:
        """Ensure a Pi-hole group exists for every Eero profile (see the AdGuard
        handler's ``resolve_groups`` for the shared rationale)."""
        group_by_name = {
            g["name"]: g["id"] for g in self.pihole_client.get_groups()
        }
        for device in devices:
            # Eero DHCP clients carry a ``profile`` attribute; Pi-hole client
            # devices do not (Pi-hole has no profile concept, and its profile is
            # stashed in ``params`` rather than a real field), so guard with
            # getattr so a mixed device list never raises.
            profile = getattr(device, "profile", None)
            if not profile:
                continue
            if profile not in group_by_name:
                created = self.pihole_client.create_group(profile)
                # create_group resolves the id by re-reading the registry; it can
                # only return None if the name truly failed to appear, so skip
                # stamping a None group id in that case.
                if created and created.get("id") is not None:
                    group_by_name[profile] = created["id"]
            group_id = group_by_name.get(profile)
            if group_id and group_id not in device.groups:
                device.groups = [*device.groups, group_id]
        return group_by_name
    def sync(
        self,
        delete: bool = False,
        overwrite: bool = False,
        keep_tags: bool = True,
        skip_unchanged: bool = True,
        sync_groups: bool = True,
    ):
        if overwrite:
            self.pihole_client.clear_clients()

        # Eero side (DHCPClient objects, as in the AdGuard handler).
        eero_clients: list[DHCPClient] = []
        for client in self.eero_client.get_clients(self.__network):
            try:
                eero_clients.append(client.to_dhcp_client())
            except ValueError:
                click.secho(
                    f"Eero device missing MAC address, skipped device named '{client.nickname}'",
                    fg="red",
                )

        # Pi-hole side (PiHoleClientDevice objects, indexed by IP).
        pihole_clients = self.pihole_client.get_clients()

        # resolve_groups stamps each device's resolved group id onto the device
        # itself, so its return value is not needed here.
        if sync_groups:
            self.resolve_groups(eero_clients + pihole_clients)

        eero_by_ip = {}
        for client in eero_clients:
            for interface in client.ip_interfaces:
                eero_by_ip[interface.ip.compressed] = client
        # Key on the device's own ``ip`` field -- the identifier the client
        # layer extracts from Pi-hole's response (v7 keeps it in ``client``,
        # v6 in a prefixed ``id``, older builds in ``ip``). Rows not keyed by
        # a parseable IP (Pi-hole v7 also keys clients by MAC or hostname)
        # are skipped: they can never match a DHCP lease and are often
        # managed by hand, so they are neither reconciled nor deleted.
        pihole_by_ip = {}
        for client in pihole_clients:
            key = _normalise_pihole_ip(client)
            if key is None:
                continue
            pihole_by_ip[key] = client
        eero_ips = set(eero_by_ip)
        pihole_ips = set(pihole_by_ip)

        click.secho(f"IPs to create in Pi-hole: {len(eero_ips - pihole_ips)}", fg="blue")
        click.secho(f"IPs to reconcile in Pi-hole (already known): {len(eero_ips & pihole_ips)}", fg="blue")
        click.secho(f"IPs to delete from Pi-hole: {len(pihole_ips - eero_ips)}", fg="blue")

        # Create: Eero IPs Pi-hole does not know about.
        for ip in sorted(eero_ips - pihole_ips):
            click.secho(f"Creating Pi-hole client for IP: {ip} for device '{eero_by_ip[ip].nickname}'", fg="green")
            device = PiHoleClientDevice.from_dhcp_client(eero_by_ip[ip])
            device.ip = ip
            self.pihole_client.add_client_device(device)

        # Update: Eero IPs Pi-hole already knows -- reconcile group membership.
        skipped = 0
        for ip in sorted(eero_ips & pihole_ips):
            dhcp_client = eero_by_ip[ip]
            current = pihole_by_ip[ip]
            device = PiHoleClientDevice.from_dhcp_client(dhcp_client)
            # ``from_dhcp_client`` defaults the device's identity to the Eero
            # device's *first* interface (usually its IPv4), but this loop
            # reconciles one Pi-hole client per interface IP. Without pinning
            # ``device.ip`` to the loop IP, every IPv6 entry's update was
            # written to the IPv4 client -- the IPv6 entry's group change then
            # never stuck and was re-attempted on every sync.
            device.ip = ip
            # Preserve the name Pi-hole already resolved and carry its raw state
            # so reconcile only touches group membership.
            device.name = current.name or device.name
            device.params = dict(current.params)
            # Pi-hole reports every client as a member of its implicit default
            # group (id 0), which this sync never assigns or manages, so ignore
            # it on both sides of the no-op comparison. Without this a settled
            # client looks changed on every run (the live set carries 0, the
            # Eero-derived desired set never does) and is re-written each sync.
            current_groups = {
                int(g) for g in current.groups if int(g) != PIHOLE_DEFAULT_GROUP
            }
            desired_groups = {
                int(g) for g in device.groups if int(g) != PIHOLE_DEFAULT_GROUP
            }
            if skip_unchanged and desired_groups == current_groups:
                skipped += 1
                continue
            # Only log "Updating" for clients that will actually be written, so
            # a skipped client cannot be mistaken for a forced update.
            click.secho(
                f"Updating Pi-hole client for IP: {ip} for device '{dhcp_client.nickname}'",
                fg="yellow",
            )
            self.pihole_client.update_client_device(device.name, device)
        if skip_unchanged and skipped:
            click.secho(
                f"Skipped {skipped} unchanged client(s), no update needed",
                fg="cyan",
            )

        # Delete: Pi-hole IPs that left the Eero DHCP list.
        if delete:
            for ip in sorted(pihole_ips - eero_ips):
                click.secho(f"Deleting Pi-hole client for IP: {ip}", fg="red")
                self.pihole_client.remove_client_device(ip)


def _env_flag(name: str) -> bool:
    """Interpret an EAG_* boolean environment variable (e.g. ``EAG_DELETE``).

    Accepts the usual truthy spellings (``1`` / ``true`` / ``yes`` / ``on``);
    anything else -- including an unset variable -- is false, so a typo in the
    value degrades to "off" rather than enabling a destructive option.
    """
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _normalise_target(target: str | None) -> list[str]:
    """Expand a ``TARGET`` selector into the ordered backends to sync.

    Accepts ``adguard`` (default), ``pihole``, or ``both`` (also ``adguard,pihole``
    / ``adguard pihole`` / comma-space variants). Unknown tokens are dropped with a
    warning so a typo degrades to "whatever valid backend was named" rather than
    crashing a scheduled run.
    """
    if not target or target.strip().lower() in ("", "adguard"):
        return ["adguard"]
    lowered = target.strip().lower()
    if lowered == "both":
        return ["adguard", "pihole"]
    backends = [token for token in lowered.replace(" ", ",").split(",") if token]
    result: list[str] = []
    for backend in backends:
        if backend in ("adguard", "pihole") and backend not in result:
            result.append(backend)
    if not result:
        click.secho(f"Unknown TARGET '{target}', defaulting to adguard", fg="yellow")
        return ["adguard"]
    return result


def _authenticate_eero(
    eero_user: str | None, eero_cookie: str | None
) -> EeroClient:
    """Build and authenticate an Eero client, prompting only when the cookie is
    absent or stale. Shared by the ``sync`` and ``run`` commands."""
    eero_client = EeroClient(eero_cookie)
    if eero_client.needs_login():
        if not eero_user:
            eero_user = click.prompt("Eero email address or phone number", type=str)
        click.echo("Authenticating Eero...")
        user_token = eero_client.login(eero_user)
        verification_code = click.prompt("Verification code from email or SMS")
        click.echo("Verifying code...")
        eero_client.login_verify(verification_code, user_token)
        click.echo("Eero successfully authenticated")
    else:
        click.echo("Using cached Eero credentials")
    return eero_client


def run_sync(
    target: str = "adguard",
    *,
    eero_user: str | None = None,
    eero_cookie: str | None = None,
    adguard_host: str | None = None,
    adguard_user: str | None = None,
    adguard_password: str | None = None,
    pihole_host: str | None = None,
    pihole_auth: str | None = None,
    pihole_password: str | None = None,
    network: str | None = None,
    delete: bool = False,
    overwrite: bool = False,
    keep_tags: bool = True,
    skip_unchanged: bool = True,
    sync_groups: bool = True,
    assume_yes: bool = False,
):
    """Authenticate Eero once, then run the selected DNS backend(s).

    The Eero network is shared across backends, so it is selected a single time
    and reused per target. A backend that is not configured for the chosen
    target is skipped with a warning rather than failing the whole run -- this is
    what makes ``TARGET=both`` safe when only one backend is actually set up.
    """
    # Resolve any unset argument from its EAG_* environment variable. Explicit
    # arguments (from the `sync` command or a direct call) win, so this is a
    # no-op for already-resolved values but lets the `run` loop run unattended
    # from a container that only supplies env vars.
    target = target or os.environ.get("EAG_TARGET") or "adguard"
    adguard_host = adguard_host or os.environ.get("EAG_ADGUARD_HOST")
    adguard_user = adguard_user or os.environ.get("EAG_ADGUARD_USER")
    adguard_password = adguard_password or os.environ.get("EAG_ADGUARD_PASS")
    pihole_host = pihole_host or os.environ.get("EAG_PIHOLE_HOST")
    pihole_auth = pihole_auth or os.environ.get("EAG_PIHOLE_AUTH")
    pihole_password = pihole_password or os.environ.get("EAG_PIHOLE_PASS")
    eero_cookie = eero_cookie or os.environ.get("EAG_EERO_COOKIE")
    network = network or os.environ.get("EAG_NETWORK")
    # EAG_DELETE is the unattended twin of the `sync` command's ``--delete``
    # flag: the `run` loop and cron containers configure everything through
    # env vars, and this lets them prune clients that left the Eero DHCP list.
    delete = delete or _env_flag("EAG_DELETE")

    eero_client = _authenticate_eero(eero_user, eero_cookie)
    backends = _normalise_target(target)
    click.echo(f"Syncing backend(s): {', '.join(backends)}")

    for backend in backends:
        if "adguard" == backend:
            if not adguard_host:
                click.secho(
                    "AdGuard not configured (set EAG_ADGUARD_HOST / --adguard-host), skipping",
                    fg="yellow",
                )
            else:
                if not assume_yes:
                    if not click.confirm("Sync AdGuard?", default=True):
                        click.secho("Skipping AdGuard sync", fg="yellow")
                        continue

                    if overwrite:
                        click.confirm(
                            "WARNING: All AdGuard clients will be deleted, confirm?",
                            abort=True,
                        )
                    if delete:
                        click.confirm(
                            "WARNING: AdGuard clients not in Eero's DHCP list will be "
                            "deleted, confirm?",
                            abort=True,
                        )
                adguard_client = AdGuardClient(adguard_host)
                if not adguard_user:
                    adguard_user = click.prompt("AdGuard username", type=str)
                if not adguard_password:
                    adguard_password = click.prompt(
                        "AdGuard password", type=str, hide_input=True
                    )
                adguard_creds = AdGuardCredentialSet(adguard_user, adguard_password)
                click.echo("Authenticating AdGuard...")
                adguard_client.authenticate(adguard_creds)
                click.echo("AdGuard successfully authenticated")
                handler = EeroAdGuardSyncHandler(
                    eero_client, adguard_client, network=network
                )
                effective_delete = False if overwrite else delete
                click.echo("Starting AdGuard sync...")
                start = timer()
                handler.sync(
                    effective_delete,
                    overwrite,
                    keep_tags=keep_tags,
                    skip_unchanged=skip_unchanged,
                    sync_groups=sync_groups,
                )
                click.echo(f"AdGuard sync complete in {round(timer() - start, 2)}s")

        if "pihole" == backend:
            if not pihole_host:
                click.secho(
                    "Pi-hole not configured (set EAG_PIHOLE_HOST / --pihole-host), "
                    "skipping",
                    fg="yellow",
                )
            else:
                if not assume_yes:
                    if not click.confirm("Sync Pi-hole?", default=True):
                        click.secho("Skipping Pi-hole sync", fg="yellow")
                        continue

                    if overwrite:
                        click.confirm(
                            "WARNING: All Pi-hole clients will be deleted, confirm?",
                            abort=True,
                        )
                    if delete:
                        click.confirm(
                            "WARNING: Pi-hole clients not in Eero's DHCP list will be "
                            "deleted, confirm?",
                            abort=True,
                        )
                pihole_creds = PiHoleCredentialSet(
                    token=pihole_auth,
                    password=pihole_password,
                )
                pihole_client = PiHoleClient(
                    pihole_host,
                    auto_auth=pihole_creds.is_configured,
                    credentials=pihole_creds,
                )
                click.echo("Pi-hole successfully authenticated")
                handler = EeroPiHoleSyncHandler(
                    eero_client, pihole_client, network=network
                )
                effective_delete = False if overwrite else delete
                click.echo("Starting Pi-hole sync...")
                start = timer()
                handler.sync(
                    effective_delete,
                    overwrite,
                    keep_tags=keep_tags,
                    skip_unchanged=skip_unchanged,
                    sync_groups=sync_groups,
                )
                click.echo(f"Pi-hole sync complete in {round(timer() - start, 2)}s")

@click.command()
@click.option(
    "--adguard-host",
    help="AdGuard Home host IP address",
    type=str,
)
@click.option(
    "--adguard-user",
    help="AdGuard Home username",
    type=str,
)
@click.option(
    "--adguard-password",
    help="AdGuard Home password",
    type=str,
)
@click.option(
    "--eero-user",
    help="Eero email address or phone number",
    type=str,
)
@click.option(
    "--eero-cookie",
    help="Eero session cookie",
    type=str,
)
@click.option(
    "--delete",
    "-d",
    is_flag=True,
    default=False,
    help="Delete clients not found in the Eero DHCP list (per --target; ignored "
    "with --overwrite). Also EAG_DELETE.",
)
@click.option(
    "--confirm",
    "-y",
    is_flag=True,
    default=False,
    help="Skip interactive confirmation",
)
@click.option(
    "--overwrite",
    "-o",
    is_flag=True,
    default=False,
    help="Delete all AdGuard clients before sync",
)
@click.option(
    "--network",
    help="Eero network to sync, by name or index (skips the interactive prompt)",
    type=str,
)
@click.option(
    "--debug",
    is_flag=True,
    default=False,
    help="Dump the full Eero account JSON to stdout and exit",
)
@click.option(
    "--keep-tags/--no-keep-tags",
    default=True,
    help="Preserve user-assigned AdGuard tags when syncing (default: keep)",
)
@click.option(
    "--skip-unchanged/--no-skip-unchanged",
    default=True,
    help="Skip PATCH requests when a device's desired state is unchanged",
)
@click.option(
    "--sync-groups/--no-sync-groups",
    default=True,
    help="Sync Eero profiles onto DNS-backend groups (AdGuard does not store "
    "profiles; Pi-hole creates a native group per profile) (default: on)",
)
@click.option(
    "--target",
    "target",
    type=str,
    default=None,
    help="DNS backend(s) to sync: 'adguard' (default), 'pihole', or 'both'. "
    "Also read from EAG_TARGET.",
)
@click.option(
    "--pihole-host",
    "pihole_host",
    type=str,
    default=None,
    help="Pi-hole Web API host/IP (e.g. http://192.168.1.5). Also EAG_PIHOLE_HOST.",
)
@click.option(
    "--pihole-auth",
    "pihole_auth",
    type=str,
    default=None,
    help="Pi-hole Web interface API token (preferred). Also EAG_PIHOLE_AUTH.",
)
@click.option(
    "--pihole-password",
    "pihole_password",
    type=str,
    default=None,
    help="Pi-hole Web UI password (fallback to a token). Also EAG_PIHOLE_PASS.",
)

def sync(
    adguard_host: str | None = None,
    adguard_user: str | None = None,
    adguard_password: str | None = None,
    eero_user: str | None = None,
    eero_cookie: str | None = None,
    delete: bool = False,
    confirm: bool = False,
    overwrite: bool = False,
    network: str | None = None,
    debug: bool = False,
    keep_tags: bool = True,
    skip_unchanged: bool = True,
    sync_groups: bool = True,
    target: str | None = None,
    pihole_host: str | None = None,
    pihole_auth: str | None = None,
    pihole_password: str | None = None,
    *args,
    **kwargs,
):
    # Load a local .env / .ENV file (if present) and resolve configuration with
    # the precedence: CLI flag > environment variable / .env file > prompt. The
    # EAG_* names match the variables consumed by the Docker / unRAID image.
    load_env()
    adguard_host, adguard_user, adguard_password, eero_cookie = apply_env_defaults(
        adguard_host, adguard_user, adguard_password, eero_cookie
    )
    # New selectors / backends resolve from their EAG_* env vars when the CLI
    # flag was not given, mirroring how EAG_NETWORK is resolved below.
    target = target or os.environ.get("EAG_TARGET", "adguard")
    pihole_host = pihole_host or os.environ.get("EAG_PIHOLE_HOST")
    pihole_auth = pihole_auth or os.environ.get("EAG_PIHOLE_AUTH")
    pihole_password = pihole_password or os.environ.get("EAG_PIHOLE_PASS")
    # Q3 (network selection): allow a non-interactive network selection via
    # ``--network`` or ``EAG_NETWORK`` so multi-network accounts work in Docker,
    # Cron, and the Makefile without the interactive prompt.
    if not network:
        network = os.environ.get("EAG_NETWORK")

    # Eero auth (shared by debug and the backend run below).
    eero_client = _authenticate_eero(eero_user, eero_cookie)
    if debug:
        # Q1(b): emit the full Eero account payload so it can be redirected to a
        # file for inspection, e.g. ``eero-sync --debug > eero_account_dump.json``.
        # The cookie is logged to stderr so stdout stays clean, parseable JSON.
        click.echo(f"Eero cookie value: {eero_client.session.cookie}", err=True)
        account = eero_client.account()
        click.echo(json.dumps(account, indent=2, default=str))
        sys.exit(0)

    run_sync(
        target=target,
        eero_user=eero_user,
        eero_cookie=eero_cookie,
        adguard_host=adguard_host,
        adguard_user=adguard_user,
        adguard_password=adguard_password,
        pihole_host=pihole_host,
        pihole_auth=pihole_auth,
        pihole_password=pihole_password,
        network=network,
        delete=delete,
        overwrite=overwrite,
        keep_tags=keep_tags,
        skip_unchanged=skip_unchanged,
        sync_groups=sync_groups,
        assume_yes=confirm,
    )
