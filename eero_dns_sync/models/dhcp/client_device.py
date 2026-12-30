from abc import ABC, abstractmethod

from .client_table import DHCPClient


class DHCPClientDevice[T](ABC):
    @abstractmethod
    def to_dhcp_client(self) -> DHCPClient:
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def from_dhcp_client(cls, dhcp_client: "DHCPClient") -> T:
        raise NotImplementedError
