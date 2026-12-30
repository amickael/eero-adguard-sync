import click

from eero_dns_sync import VERSION
from eero_dns_sync.commands import clear, run, sync


@click.group()
@click.version_option(VERSION)
def cli():
    pass


cli.add_command(sync)
cli.add_command(run)
cli.add_command(clear)


if __name__ == "__main__":
    cli()
