"""Tests run against fake AWS responses, so they need no account and cost nothing."""

from typing import Any
from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from tagaudit.audit import Finding, audit_ec2_tags
from tagaudit.cli import app

runner = CliRunner()


def fake_page(*instances: tuple[str, list[tuple[str, str]]]) -> dict[str, Any]:
    """Build one page of a fake describe_instances response."""
    built = []
    for instance_id, tags in instances:
        inst: dict[str, Any] = {"InstanceId": instance_id}
        if tags:  # like real AWS, leave "Tags" out when there are none
            inst["Tags"] = [{"Key": k, "Value": v} for k, v in tags]
        built.append(inst)
    return {"Reservations": [{"Instances": built}]}


def mock_aws(pages: list[dict[str, Any]]) -> Any:
    """Patch boto3 so audit_ec2_tags receives our fake pages."""
    patcher = patch("tagaudit.audit.boto3.client")
    client = patcher.start()
    paginator = MagicMock()
    paginator.paginate.return_value = pages
    client.return_value.get_paginator.return_value = paginator
    return patcher


def test_flags_missing_tags() -> None:
    patcher = mock_aws(
        [
            fake_page(
                ("i-good", [("Project", "clearops"), ("Owner", "vivian"), ("Env", "dev")]),
                ("i-bad", [("Project", "clearops"), ("Name", "web-1")]),
            )
        ]
    )
    results = audit_ec2_tags("us-east-1", ["Project", "Owner", "Env"])
    patcher.stop()

    assert results[0] == Finding("i-good", None, [])
    assert results[1].name == "web-1"
    assert set(results[1].missing) == {"Owner", "Env"}


def test_instance_with_no_tags_at_all() -> None:
    patcher = mock_aws([fake_page(("i-bare", []))])
    results = audit_ec2_tags("us-east-1", ["Project"])
    patcher.stop()

    assert results == [Finding("i-bare", None, ["Project"])]


def test_cli_exits_1_when_violations_found() -> None:
    with patch("tagaudit.cli.audit_ec2_tags", return_value=[Finding("i-bad", "web", ["Owner"])]):
        result = runner.invoke(app, ["ec2"])
    assert result.exit_code == 1
    assert "i-bad" in result.output


def test_cli_exits_0_when_all_compliant() -> None:
    with patch("tagaudit.cli.audit_ec2_tags", return_value=[Finding("i-good", "web", [])]):
        result = runner.invoke(app, ["ec2"])
    assert result.exit_code == 0
    assert "All 1 instances" in result.output


def test_cli_exits_0_with_no_instances() -> None:
    with patch("tagaudit.cli.audit_ec2_tags", return_value=[]):
        result = runner.invoke(app, ["ec2", "--region", "eu-west-1"])
    assert result.exit_code == 0
    assert "eu-west-1" in result.output
