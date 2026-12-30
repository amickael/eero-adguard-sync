from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field

from eero_dns_sync.models.dhcp import DHCPClient, DHCPClientDevice

# Pi-hole's implicit "default group" id. Pi-hole reports every client as a
# member of this group and the membership can neither be assigned nor removed
# through the API, so any live-vs-desired group comparison must ignore it --
# counting it makes every settled client look perpetually changed.
PIHOLE_DEFAULT_GROUP: int = 0


@dataclass
class PiHoleClientDevice(DHCPClientDevice):
    """A Pi-hole client (a device Pi-hole knows about, addressed by IP).

    Pi-hole models a client differently from AdGuard Home: a Pi-hole client is
    keyed by its IP address (optionally a friendly name) and has no tag system of
    its own, so the only Eero-derived state that carries across is its
    ``groups`` membership. ``tags`` and ``params`` are kept for interface parity
    with :class:`eero_dns_sync.models.adguard.client_device.AdGuardClientDevice`
    so the two backends can be handled uniformly, but a Pi-hole client never
    writes a tag.
    """

    # The Pi-hole client identifier. In practice this is an IPv4/IPv6 address;
    # Pi-hole's API accepts the plain IP for create/update/delete calls.
    ip: str
    # Friendly name; empty string when Pi-hole resolved none.
    name: str = ""
    # Native Pi-hole group ids this client belongs to, resolved from the Eero
    # profile. Empty by default so a client with no profile keeps its existing
    # membership rather than being silently emptied.
    groups: list[int] = field(default_factory=list)
    # Parity field only; Pi-hole has no tags. Always empty for a real Pi-hole
    # client, kept so the handler treats both backends the same way.
    tags: list[str] = field(default_factory=list)
    # The raw Pi-hole client object, carried like AdGuard's ``params`` so the
    # update path can diff the full current state without clobbering fields the
    # sync does not manage.
    params: dict = field(default_factory=dict)

    @property
    def ip_address(self) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
        return ipaddress.ip_address(self.ip)

    @classmethod
    def from_dhcp_client(cls, dhcp_client: DHCPClient) -> PiHoleClientDevice:
        """Build a desired Pi-hole client from a DHCP client.

        Pi-hole addresses clients by IP, so the first IP interface is the
        client's identity. The resolved Eero profile group ids ride along in
        ``groups`` so the handler can reconcile membership in one pass.
        """
        ip = str(dhcp_client.ip_interfaces[0].ip) if dhcp_client.ip_interfaces else ""
        return cls(
            ip=ip,
            name=dhcp_client.nickname,
            groups=list(dhcp_client.groups),
            tags=list(dhcp_client.tags),
            params=dict(dhcp_client.instance.params)
            if getattr(dhcp_client.instance, "params", None)
            else {},
        )

    def to_dhcp_client(self) -> DHCPClient:
        return DHCPClient(
            mac_address=None,
            ip_interfaces=[self.ip_address],
            nickname=self.name or self.ip,
            instance=self,
            tags=self.tags,
            profile=self.params.get("profile"),
            groups=self.groups,
        )
