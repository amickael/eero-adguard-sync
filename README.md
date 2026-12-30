# Eero-DNS-Sync
Sync your Eero DHCP client list to AdGuard Home and/or Pi-hole.

> [!NOTE]
> **This is a fork of [amickael/eero-adguard-sync](https://github.com/amickael/eero-adguard-sync).**
>
> This fork is maintained at [bkushner1313/eero-dns-sync](https://github.com/bkushner1313/eero-dns-sync).
> Beyond the original AdGuard Home sync, it adds [Pi-hole](https://pi-hole.net/)
> as a second backend (Eero profiles map onto native Pi-hole groups), a `run`
> loop for long-lived containers, and unRAID templates. See [FORK.md](FORK.md)
> for provenance and the roadmap.

[![Release](https://github.com/bkushner1313/eero-dns-sync/actions/workflows/python-publish.yml/badge.svg)](https://github.com/bkushner1313/eero-dns-sync/actions/workflows/python-publish.yml)
[![CI](https://github.com/bkushner1313/eero-dns-sync/actions/workflows/ci.yml/badge.svg)](https://github.com/bkushner1313/eero-dns-sync/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/eero-dns-sync?color=blue)](https://pypi.org/project/eero-dns-sync/)
[![Python](https://img.shields.io/pypi/pyversions/eero-dns-sync)](https://pypi.org/project/eero-dns-sync/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

Table of Contents
=================
* [Eero-DNS-Sync](#eero-dns-sync)
   * [Dependencies](#-dependencies)
   * [Installation](#️-installation)
   * [Usage](#-usage)
   * [Options](#️-options)
      * [`eero-sync`](#eero-sync)
      * [`eero-sync sync`](#eero-sync-sync)
      * [`eero-sync run`](#eero-sync-run)
      * [`eero-sync clear`](#eero-sync-clear)
   * [Configuration](#-configuration)
      * [`.env` file](#env-file)
   * [Autocompletion](#-autocompletion)
      * [bash](#bash)
      * [zsh](#zsh)
   * [Docker](#-docker)
      * [unRAID](#unraid)
   * [Development](#-development)
   * [License](#️-license)

## 👶 Dependencies
* [Python 3.12 or higher](https://www.python.org/downloads/)

## 🛠️ Installation
Install from PyPI using `pip`, you may need to use `pip3` depending on your installation:

```shell
pip install eero-dns-sync
```

This installs the `eero-sync` command; the legacy `eag-sync` name from the
original project is also installed and behaves identically. To install from
source instead, see [Development](#-development).

## 🚀 Usage
**eero-sync** is a command-line program to sync your Eero DHCP client list to AdGuard Home, Pi-hole, or both. It is a one-way sync from Eero to the DNS backend(s). It requires Python interpreter version 3.12+.

To run a one-off sync process run the `eero-sync sync` command, you can find a full list of options below. Sample usage:
```shell
eero-sync sync
```

You may be prompted for an Eero email or SMS code the first time you run this program. Your credentials never leave your computer, all processing is done client side. On multi-network accounts you are asked which network to sync; pass `--network` (or `EAG_NETWORK`) to skip that prompt.

For unattended use — containers, cron boxes, NAS boxes — the `run` command performs the same sync on an interval. This is what the Docker image runs by default:
```shell
eero-sync run            # sync every EAG_INTERVAL (default: 3600s)
eero-sync run --once     # a single pass, then exit
```

To clear all locally cached credentials run the `clear` command:
```shell
eero-sync clear
```

## ⚙️ Options
### `eero-sync`
```
Usage: eero-sync [OPTIONS] COMMAND [ARGS]...

Options:
  --version  Show the version and exit.
  --help     Show this message and exit.

Commands:
  clear
  run    Loop the sync on an interval (the container / unRAID entry-point).
  sync
```

### `eero-sync sync`
```
Usage: eero-sync sync [OPTIONS]

Options:
  --adguard-host TEXT             AdGuard Home host IP address
  --adguard-user TEXT             AdGuard Home username
  --adguard-password TEXT         AdGuard Home password
  --eero-user TEXT                Eero email address or phone number
  --eero-cookie TEXT              Eero session cookie
  -d, --delete                    Delete clients not found in the Eero DHCP
                                  list (per --target; ignored with
                                  --overwrite). Also EAG_DELETE.
  -y, --confirm                   Skip interactive confirmation
  -o, --overwrite                 Delete all AdGuard clients before sync
  --network TEXT                  Eero network to sync, by name or index
                                  (skips the interactive prompt)
  --debug                         Dump the full Eero account JSON to stdout
                                  and exit
  --keep-tags / --no-keep-tags    Preserve user-assigned AdGuard tags when
                                  syncing (default: keep)
  --skip-unchanged / --no-skip-unchanged
                                  Skip PATCH requests when a device's desired
                                  state is unchanged
  --sync-groups / --no-sync-groups
                                  Sync Eero profiles onto DNS-backend groups
                                  (AdGuard does not store profiles; Pi-hole
                                  creates a native group per profile)
                                  (default: on)
  --target TEXT                   DNS backend(s) to sync: 'adguard' (default),
                                  'pihole', or 'both'. Also read from
                                  EAG_TARGET.
  --pihole-host TEXT              Pi-hole Web API host/IP (e.g.
                                  http://192.168.1.5). Also EAG_PIHOLE_HOST.
  --pihole-auth TEXT              Pi-hole Web interface API token (preferred).
                                  Also EAG_PIHOLE_AUTH.
  --pihole-password TEXT          Pi-hole Web UI password (fallback to a
                                  token). Also EAG_PIHOLE_PASS.
  --help                          Show this message and exit.
```

### `eero-sync run`
```
Usage: eero-sync run [OPTIONS]

  Loop the sync on an interval (the container / unRAID entry-point).

  Resolves the full configuration from environment variables (the same
  ``EAG_*`` names as the ``sync`` command) and runs it, repeating every
  ``--interval`` / ``EAG_INTERVAL`` seconds. This is what the Docker and
  unRAID images run by default so a long-lived container keeps the Eero list
  in sync. Pass ``--once`` to run a single pass and exit, and ``--delete`` (or
  ``EAG_DELETE=true``) to also prune clients that left the Eero DHCP list.

Options:
  --target TEXT    DNS backend(s) to sync: 'adguard' (default), 'pihole', or
                   'both'. Also EAG_TARGET.
  --interval TEXT  How often to run, e.g. 30s, 15m, 2h, 1d, or bare seconds.
                   Also EAG_INTERVAL.
  --once           Run a single sync and exit instead of looping.
  -d, --delete     Delete clients not in the Eero DHCP list on every pass.
                   Also EAG_DELETE.
  --help           Show this message and exit.
```

### `eero-sync clear`
```
Usage: eero-sync clear [OPTIONS]

Options:
  -y, --confirm  Skip interactive confirmation
  --help         Show this message and exit.
```

The legacy `eag-sync` command accepts exactly the same commands and options.

## 🔑 Configuration

Credentials and settings can be supplied via environment variables instead of
command-line flags, which is handy for cron jobs, the Docker image, or when you
want to keep secrets out of your shell history. The variable names match those
used by the [Docker image](#-docker).

| Variable | Option | Description |
|----------|--------|-------------|
| `EAG_ADGUARD_HOST` | `--adguard-host` | AdGuard Home host IP address |
| `EAG_ADGUARD_USER` | `--adguard-user` | AdGuard Home username |
| `EAG_ADGUARD_PASS` | `--adguard-password` | AdGuard Home password |
| `EAG_EERO_COOKIE` | `--eero-cookie` | Eero session cookie value, from the `--debug` output of `eero-sync sync` (skips the interactive login) |
| `EAG_NETWORK` | `--network` | Eero network to sync, by name or index (skips the multi-network prompt) |
| `EAG_TARGET` | `--target` | DNS backend(s) to sync: `adguard` (default), `pihole`, or `both` |
| `EAG_PIHOLE_HOST` | `--pihole-host` | Pi-hole Web API host, e.g. `http://192.168.1.5` |
| `EAG_PIHOLE_AUTH` | `--pihole-auth` | Pi-hole Web interface API token (preferred) |
| `EAG_PIHOLE_PASS` | `--pihole-password` | Pi-hole Web UI password (fallback when no token is set) |
| `EAG_DELETE` | `--delete` / `-d` | Prune clients that are no longer in the Eero DHCP list on every pass. Truthy values: `1`, `true`, `yes`, `on` |

A backend that is not configured is skipped with a warning rather than failing
the run.

### `.env` file

To keep these out of your shell history, put them in a `.env` (or `.ENV`) file
in the project directory. It is loaded automatically on every run and is
git-ignored. A template is included:

```shell
cp .env.example .env
$EDITOR .env
```

**Precedence** (highest to lowest): command-line flag → variable already
exported in your shell → `.env` / `.ENV` file → interactive prompt.

## 🔮 Autocompletion
To enable tab completion you will need to configure your preferred shell to use it. Currently `bash` and `zsh` are supported.

This configuration is totally optional, but may be useful if you use `eero-sync` often.

### bash
Add the following to `~/.bashrc`:
```shell
eval "$(_EERO_SYNC_COMPLETE=bash_source eero-sync)"
```

### zsh
Add the following to `~/.zshrc`:
```shell
eval "$(_EERO_SYNC_COMPLETE=zsh_source eero-sync)"
```

For the legacy `eag-sync` command, use `_EAG_SYNC_COMPLETE` instead.

## 🐋 Docker
A Docker image is published on Docker Hub as [`bkushner1313/eero-dns-sync`](https://hub.docker.com/r/bkushner1313/eero-dns-sync), tagged per release (e.g. `0.3.3`). The container runs `eero-sync run` in the foreground and keeps the Eero DHCP list in sync — no ports need to be published, all traffic is outbound HTTP to your Eero / AdGuard / Pi-hole.

```shell
docker run --rm \
  -e EAG_EERO_COOKIE=... \
  -e EAG_TARGET=adguard \
  -e EAG_ADGUARD_HOST=http://192.168.1.100 \
  -e EAG_ADGUARD_USER=admin \
  -e EAG_ADGUARD_PASS=secret \
  bkushner1313/eero-dns-sync:0.3.3
```

Every `EAG_*` variable in the [Configuration](#-configuration) table above is
honored by the image. Unattended containers should pass `EAG_EERO_COOKIE` so no
interactive Eero login is needed — grab it from the `--debug` output of
`eero-sync sync`.

**Container-only variables:**

| Variable | Name | Notes | Required | Default |
|----------|------|-------|----------|---------|
| `EAG_MODE` | Run mode | `loop` — sync forever every `EAG_INTERVAL` (recommended); `once` — a single pass and exit; `cron` — install `EAG_CRON_SCHEDULE` and run the cron daemon in the foreground | No | `loop` |
| `EAG_INTERVAL` | Sync interval | How often loop mode runs: bare seconds, or `15m` / `2h` / `1d` | No | `3600` |
| `EAG_CRON_SCHEDULE` | Cron schedule | Cron expression used only when `EAG_MODE=cron`. See [crontab.guru](https://crontab.guru) for examples | No | `0 0 * * *` |

You can also build the image locally, straight from the repository source (the
same image the CI workflow builds):

```shell
docker build -t eero-dns-sync .
```

### unRAID
A ready-made unRAID Community Application template lives in
[`unraid/eero-sync.yml`](unraid/eero-sync.yml). Point unRAID's *Add Container*
at the published image (or drop the template into a community-apps repository)
and every `EAG_*` variable above renders as a form.

## 🔧 Development
```shell
git clone https://github.com/bkushner1313/eero-dns-sync.git
cd eero-dns-sync
make venv          # isolated .venv with the project + pinned dev dependencies
```

Package metadata and all dependencies (runtime and `dev`) are declared once in
[`pyproject.toml`](pyproject.toml). The pinned lock files (`requirements.lock`
and `requirements-dev.lock`) are compiled from it with `make lock`, and
`make install-dev` installs from the lock so CI and a local checkout build the
exact same environment. For a loose install without the lock, use
`pip install -e ".[dev]"`.

Common targets (`make help` lists them all):

| Target | What it does |
|--------|--------------|
| `make install-dev` | Install the package plus the pinned dev dependencies |
| `make lint` | Lint the project with ruff |
| `make format` | Auto-fix and lint with ruff |
| `make test` | Run the test suite with pytest |
| `make check` | Lint + test — the local CI gate |
| `make lock` | Re-pin the lock files from `pyproject.toml` |
| `make run` / `make sync` / `make clear` | Run the CLI (`ARGS=...` forwards extra flags) |

## ⚖️ License
[MIT © 2022 Andrew Mickael](LICENSE) — this fork continues under the same
license. See [FORK.md](FORK.md) for the fork's provenance.
