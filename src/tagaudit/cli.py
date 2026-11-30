"""tagaudit: find AWS resources that are missing required tags."""

from __future__ import annotations

import logging
from typing import Annotated

import typer
from botocore.exceptions import BotoCoreError, ClientError
from rich.console import Console
from rich.table import Table

from tagaudit import __version__
from tagaudit.audit import audit_ec2_tags

DEFAULT_REQUIRED = ["Project", "Owner", "Env"]

app = typer.Typer(no_args_is_help=True, help=__doc__)
console = Console()
log = logging.getLogger("tagaudit")


@app.callback()
def main() -> None:
    """Set up logging once, before any command runs."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


@app.command()
def ec2(
    region: Annotated[str, typer.Option(help="AWS region to scan.")] = "us-east-1",
    required: Annotated[
        list[str] | None,
        typer.Option(
            "--required",
            "-r",
            help="Required tag key. Repeat for more. Default: Project, Owner, Env.",
        ),
    ] = None,
) -> None:
    """List EC2 instances missing required tags. Exits 1 if any are found."""
    keys = required or DEFAULT_REQUIRED

    try:
        findings = audit_ec2_tags(region=region, required=keys)
    except (ClientError, BotoCoreError) as err:
        console.print(f"[red]AWS call failed:[/red] {err}")
        raise typer.Exit(code=2) from err

    violations = [f for f in findings if f.missing]

    if not findings:
        console.print(f"No running or stopped instances in {region}.")
        return
    if not violations:
        console.print(f"[green]All {len(findings)} instances have: {', '.join(keys)}[/green]")
        return

    table = Table(title=f"EC2 tag audit: {region}")
    table.add_column("Instance ID")
    table.add_column("Name")
    table.add_column("Missing tags", style="red")
    for f in violations:
        table.add_row(f.instance_id, f.name or "-", ", ".join(f.missing))

    console.print(table)
    log.warning("%d of %d instances are missing required tags.", len(violations), len(findings))
    raise typer.Exit(code=1)


@app.command()
def version() -> None:
    """Show the tagaudit version."""
    console.print(f"tagaudit {__version__}")
