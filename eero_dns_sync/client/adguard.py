from dataclasses import asdict
from typing import ClassVar
from urllib.parse import urlparse

from eero_dns_sync.models import AdGuardClientDevice, AdGuardCredentialSet
from eero_dns_sync.utils import BaseURLSession

# AdGuard Home API documentation: https://github.com/AdguardTeam/AdGuardHome/wiki/AdGuard-Home-API

class AdGuardClient:
    model_fields: ClassVar[set[str]] = {
        "ids",
        "name",
        "tags",
        # "groups",
        "use_global_settings",
        "use_global_blocked_services",
    }

    def __init__(
        self,
        server_ip: str,
        auto_auth: bool = False,
        credentials: AdGuardCredentialSet = None,
        timeout: float = 10.0,
    ):
        if not server_ip.endswith("/"):
            server_ip += "/"
        server_url = urlparse(server_ip, "http").geturl().replace("///", "//")
        self.session = BaseURLSession(server_url, timeout=timeout)
        self.__logged_in = False
        if auto_auth:
            if not isinstance(credentials, AdGuardCredentialSet):
                raise ValueError(
                    "Parameter 'credentials' is required when 'auto_auth' is True"
                )
            self.authenticate(credentials)

    @property
    def is_authenticated(self) -> bool:
        return self.__logged_in

    def authenticate(self, credentials: AdGuardCredentialSet):
        resp = self.session.post("control/login", json=asdict(credentials))
        resp.raise_for_status()
        self.__logged_in = True

    def get_clients(self) -> list[AdGuardClientDevice]:
        resp = self.session.get("control/clients")
        resp.raise_for_status()
        data = resp.json()
        clients: list[AdGuardClientDevice] = []
        client_list = data["clients"]
        if not client_list:
            return []
        for client in client_list:
            new_client = {}
            for key in self.model_fields:
                # ``groups`` is only present on AdGuard builds that support client
                # groups; default to an empty list so older servers don't error.
                if key == "groups":
                    new_client[key] = client.get("groups") or []
                else:
                    new_client[key] = client[key]
            clients.append(AdGuardClientDevice(**new_client, params=client))
        return clients

    def __perform_client_action(self, endpoint: str, payload: dict) -> dict:
        resp = self.session.post(endpoint, json=payload)
        resp.raise_for_status()
        return payload

    def add_client_device(self, device: AdGuardClientDevice) -> dict:
        # Send only the fields AdGuard's add request accepts. ``params`` is a
        # private carry-over of the raw object read back from the server, so it
        # is excluded here -- see :meth:`request_payload`.
        payload = device.request_payload
        return self.__perform_client_action("control/clients/add", payload)

    def remove_client_device(self, device_name: str) -> dict:
        payload = {"name": device_name}
        return self.__perform_client_action("control/clients/delete", payload)

    def update_client_device(
        self, device_name: str, device: AdGuardClientDevice
    ) -> dict:
        # AdGuard replaces the client's whole state, so the desired state is the
        # device's current field values -- not a merge of the raw ``params`` blob
        # (which carries the nested ``name`` object and version-specific keys that
        # make the server reject the body with HTTP 400).

        # For update operations, we should follow the same pattern as add but
        # include the device name at the top level as expected by the API
        payload = device.request_payload

        # Ensure the payload has a name field (some versions of AdGuard require this)
        if "name" not in payload:
            payload["name"] = device_name

        # Validate that all fields are properly formatted to avoid 400 errors
        for field in ["ids", "tags"]:
            if payload.get(field) is None:
                payload[field] = []
            elif not isinstance(payload.get(field), list):
                # Convert single values to lists, but handle edge cases
                if payload.get(field) == "":
                    payload[field] = []
                else:
                    payload[field] = [payload[field]]

        return self.__perform_client_action("control/clients/update", payload)

    def get_groups(self) -> list[dict]:
        """Return the raw AdGuard client groups (``id``/``name``/``comment``...).

        Used by the sync handler to build a ``profile name -> group id`` map.
        """
        resp = self.session.get("control/groups")
        resp.raise_for_status()
        return resp.json().get("groups", [])

    def create_group(self, name: str, comment: str = "") -> dict:
        """Create a client group and return the created group object.

        AdGuard rejects a duplicate name; callers are expected to consult
        :meth:`get_groups` first so this is only called for a name that does
        not yet exist.
        """
        payload = {"name": name, "comment": comment}
        resp = self.session.post(
            "control/groups",
            json=payload,
        )
        resp.raise_for_status()
        return resp.json()

    def update_device_groups(
        self, device_name: str, groups: list[int]
    ) -> dict:
        """Set the full group membership for a single client.

        AdGuard replaces the client's group list wholesale, so callers pass the
        complete desired set (existing groups merged with any newly mapped
        profile group) rather than an incremental delta.
        """
        # Ensure we don't send None or invalid data that might cause AdGuard to reject the request
        # if groups is None:
        #     groups = []
        # elif not isinstance(groups, list):
        #     groups = [groups]

        payload = {"name": device_name, "data": {"groups": groups}}
        return self.__perform_client_action("control/clients/update", payload)

    def clear_clients(self):
        clients = self.get_clients()
        for client in clients:
            self.remove_client_device(client.name)
