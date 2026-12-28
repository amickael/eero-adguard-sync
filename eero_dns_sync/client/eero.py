from __future__ import annotations

import os
from typing import ClassVar

import click
import eero

from eero_dns_sync.models import EeroClientDevice, EeroNetworkDevice
from eero_dns_sync.utils import app_paths


class CookieStore(eero.SessionStorage):
    # See: https://github.com/343max/eero-client/blob/master/sample.py
    def __init__(self, cookie_file):
        self.cookie_file = os.path.abspath(cookie_file)

        try:
            with open(self.cookie_file, "r") as f:
                self.__cookie = f.read()
        except OSError:
            self.__cookie = None

    @property
    def cookie(self):
        return self.__cookie

    @cookie.setter
    def cookie(self, cookie):
        self.__cookie = cookie
        with open(self.cookie_file, "w+") as f:
            f.write(self.__cookie)


class EeroClient(eero.Eero):
    device_model_fields: ClassVar[set[str]] = {"ips", "mac", "nickname", "device_type"}
    eero_model_fields: ClassVar[set[str]] = {
        "mac_address",
        "ip_address",
        "model",
        "location",
        "gateway",
        "ipv6_addresses",
    }
    cookie_path = os.path.join(app_paths.app_data_path, "session.cookie")

    def __init__(self, cookie: str | None = None):
        session = CookieStore(self.cookie_path)
        if cookie:
            session.cookie = cookie
        super().__init__(session)

    @classmethod
    def clear_credentials(cls):
        try:
            os.remove(cls.cookie_path)
        except FileNotFoundError:
            pass

    def get_clients(self, network: str) -> list[EeroClientDevice]:
        devices: list[EeroClientDevice] = []
        for device in self.devices(network):
            new_device = {}

            # click.echo(device)

            for key in self.device_model_fields:
                new_device[key] = device[key]
            # Capture the Eero profile name verbatim (Option C). Eero sends
            # ``profile`` as a nested ``{"url", "name", "paused"}`` object, or
            # omits it entirely for un-profiled devices; both map to ``None``.
            profile = device.get("profile") or {}
            profile_name = profile.get("name") if isinstance(profile, dict) else None
            if new_device["nickname"]:
                devices.append(EeroClientDevice(profile=profile_name, **new_device))
        for device in self.eeros(network):
            new_device = {}
            for key in self.eero_model_fields:
                new_device[key] = device[key]
            devices.append(EeroNetworkDevice(**new_device).as_client_device())
        return devices
