import ipaddress
from dataclasses import asdict, dataclass, field

import macaddress

from eero_dns_sync.models.dhcp import DHCPClient, DHCPClientDevice

# AdGuard Home only accepts these client tags (see internal/client/storage.go).
# Any other tag (e.g., Eero profile names like "Iot") is rejected with
# HTTP 400 "invalid tag: %q". Filter tags here so the wire payload always contains
# only tags AdGuard knows about.
ALLOWED_TAGS = frozenset({
    "device_audio",
    "device_camera",
    "device_gameconsole",
    "device_laptop",
    "device_nas",
    "device_other",
    "device_pc",
    "device_phone",
    "device_printer",
    "device_securityalarm",
    "device_tablet",
    "device_tv",

    "os_android",
    "os_ios",
    "os_linux",
    "os_macos",
    "os_other",
    "os_windows",

    "user_admin",
    "user_child",
    "user_regular",
})


@dataclass
class AdGuardClientDevice(DHCPClientDevice):
    ids: list[str]
    name: str
    tags: list[str]
    use_global_settings: bool = True
    use_global_blocked_services: bool = True
    params: dict = field(default_factory=dict)

    @property
    def update_dict(self) -> dict:
        data = asdict(self)
        data.pop("use_global_settings")
        data.pop("use_global_blocked_services")
        return data

    @property
    def request_payload(self) -> dict:
        """The exact ``data`` body AdGuard accepts for a client add/update.

        AdGuard's ``/control/clients`` endpoints decode ``data`` into a strict
        ``Client`` struct and reject the whole request (HTTP 400) on any field it
        does not know -- or ``name`` in a shape it does not expect. The
        :attr:`params` field is a private carry-over of the *raw* object read
        back from the server (which also nests ``name`` and may hold
        version-specific keys), so it must never be sent. This returns only the
        fields AdGuard's request schema accepts, built from the model's own typed
        fields: ``ids``, ``name``, ``tags``, ``use_global_settings``,
        ``use_global_blocked_services``.
        """
        return {
            "ids": self.ids,
            "name": self.name,
            "tags": [tag for tag in self.tags if tag in ALLOWED_TAGS],
            "use_global_settings": self.use_global_settings,
            "use_global_blocked_services": self.use_global_blocked_services,
        }

    @property
    def filter_tags(self) -> list[str]:
        """Return ``tags`` limited to AdGuard's allowed client tags."""
        return [tag for tag in self.tags if tag in ALLOWED_TAGS]

    @classmethod
    def merge_tags(cls, *tag_lists: list[str]) -> list[str]:
        """Combine tag lists, de-duplicating while preserving first-seen order.

        Used by the sync handler to merge the user-assigned tags already stored
        on an AdGuard client with the Eero-derived tag, so a sync never
        clobbers tags the user set in the AdGuard UI.
        """
        merged: list[str] = []
        seen: set[str] = set()
        for tags in tag_lists:
            for tag in tags:
                if tag and tag not in seen:
                    seen.add(tag)
                    merged.append(tag)
        return merged

    @property
    def mac_address(self) -> macaddress.MAC:
        for identifier in self.ids:
            try:
                return macaddress.MAC(identifier)
            except ValueError:
                continue
        raise ValueError("No valid MAC address")

    @property
    def ip_addresses(
        self,
    ) -> list[ipaddress.IPv4Interface | ipaddress.IPv6Interface]:
        ip_addresses = []
        for identifier in self.ids:
            try:
                ip_addresses.append(ipaddress.ip_interface(identifier))
            except ValueError:
                continue
        return ip_addresses

    @classmethod
    def from_dhcp_client(cls, dhcp_client: "DHCPClient") -> "AdGuardClientDevice":
        # Always build a fresh device. When the source instance is already an
        # ``AdGuardClientDevice`` (as on the update path), returning it by
        # reference would let the caller's in-place merges (tags, groups) mutate
        # the *current* state, breaking the no-op skip -- so copy instead.
        return cls(
            ids=list(dhcp_client.identifiers),
            name=dhcp_client.nickname,
            tags=list(dhcp_client.tags),
            params=dict(dhcp_client.instance.params)
            if getattr(dhcp_client.instance, "params", None)
            else {},
        )

    def to_dhcp_client(self) -> DHCPClient:
        return DHCPClient(
            mac_address=self.mac_address,
            ip_interfaces=self.ip_addresses,
            nickname=self.name,
            instance=self,
            tags=self.tags,
            profile=self.params.get("profile"),
        )
