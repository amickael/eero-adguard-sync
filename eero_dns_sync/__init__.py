"""Eero-DNS-Sync — a fork of amickael/eero-adguard-sync.

Syncs the Eero DHCP client list to AdGuard Home. This fork (maintained at
github.com/bkushner1313/eero-dns-sync) also plans to sync with Pi-hole.
See FORK.md for provenance and the roadmap.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    # ``version()`` is the modern importlib.metadata API and is available on
    # every supported Python version (3.8+).
    VERSION = version("eero-dns-sync")
except PackageNotFoundError:
    # Fall back to the project version when the distribution metadata is not
    # installed (e.g. running from a source checkout).
    VERSION = "0.3.3"
