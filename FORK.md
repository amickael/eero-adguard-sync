# About this fork

This project is a **fork** of
[amickael/eero-adguard-sync](https://github.com/amickael/eero-adguard-sync).
All original work is © Andrew Mickael and released under the MIT License.

## Why the fork

The upstream project syncs the Eero DHCP client list to **AdGuard Home**. This
fork, hosted at
[bkushner1313/eero-dns-sync](https://github.com/bkushner1313/eero-dns-sync),
generalizes the "Eero → DNS" sync so that it can target more than one DNS
ad-blocker.

## Roadmap

- **AdGuard Home** — supported (inherited from upstream).
- **Pi-hole** — supported. The sync layer pushes the same Eero DHCP client
  list to a [Pi-hole](https://pi-hole.net/) instance, in addition to AdGuard
  Home, and maps Eero profiles onto native Pi-hole groups.

## Syncing with upstream

The original repository is available as the `upstream` git remote so patches can
be pulled without ever pushing back to it:

```shell
git remote add upstream https://github.com/amickael/eero-adguard-sync.git
git fetch upstream
git merge upstream/master
```

Pushes target the fork's `origin` remote
(`https://github.com/bkushner1313/eero-dns-sync.git`), so the original
repository is never modified.
