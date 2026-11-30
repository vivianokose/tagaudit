"""Tag-audit logic, kept separate from the CLI so it can be tested without AWS."""

from __future__ import annotations

from dataclasses import dataclass

import boto3

# Terminated instances stay visible for about an hour. They are already gone, so skip them.
LIVE_STATES = ["pending", "running", "stopping", "stopped"]


@dataclass
class Finding:
    """One instance and the required tags it is missing (empty list means compliant)."""

    instance_id: str
    name: str | None
    missing: list[str]


def audit_ec2_tags(region: str, required: list[str]) -> list[Finding]:
    """Return a Finding for every live EC2 instance in the region."""
    ec2 = boto3.client("ec2", region_name=region)
    paginator = ec2.get_paginator("describe_instances")
    pages = paginator.paginate(Filters=[{"Name": "instance-state-name", "Values": LIVE_STATES}])

    findings: list[Finding] = []
    for page in pages:
        for reservation in page["Reservations"]:
            for instance in reservation.get("Instances", []):
                # AWS leaves "Tags" out entirely when an instance has none.
                tags = {t["Key"]: t["Value"] for t in instance.get("Tags", [])}
                missing = [key for key in required if key not in tags]
                findings.append(Finding(instance["InstanceId"], tags.get("Name"), missing))
    return findings
