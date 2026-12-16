"""Old EBS snapshots that no AMI uses."""

from __future__ import annotations

from typing import Any, ClassVar

from aws_waste_hunter.accounts import account_id_of
from aws_waste_hunter.checks import _images
from aws_waste_hunter.metrics import MetricBudget
from aws_waste_hunter.models import Finding
from aws_waste_hunter.pricing import PriceBook
from aws_waste_hunter.readonly import client


class OldSnapshots:
    id: ClassVar[str] = "snapshot-old"
    required_actions: ClassVar[tuple[str, ...]] = (
        "ec2:DescribeSnapshots",
        "ec2:DescribeImages",
        "sts:GetCallerIdentity",
    )

    def run(
        self,
        session: Any,
        region: str,
        prices: PriceBook,
        budget: MetricBudget | None = None,
    ) -> list[Finding]:
        ec2 = client(session, "ec2", region)
        # An explicit account id, not "self": equivalent on AWS, and exact in local emulators.
        account = account_id_of(session)
        cutoff = _images.cutoff()
        # Snapshots behind any AMI are left to ami-unused so nothing is counted twice.
        ami_backed = {
            sid
            for image in _images.own_images(ec2, account)
            for sid, _ in _images.image_snapshots(image)
        }
        findings: list[Finding] = []
        pages = ec2.get_paginator("describe_snapshots").paginate(OwnerIds=[account])
        for page in pages:
            for snap in page["Snapshots"]:
                # Own snapshots only, whatever the API returns.
                if snap["OwnerId"] != account:
                    continue
                if snap["State"] != "completed" or snap.get("StorageTier") == "archive":
                    continue
                if snap["StartTime"] > cutoff or snap["SnapshotId"] in ami_backed:
                    continue
                # AWS Backup owns the lifecycle of its recovery points.
                if any(t["Key"].startswith("aws:backup") for t in snap.get("Tags", [])):
                    continue
                size = int(snap["VolumeSize"])
                cost = round(size * prices.snapshot_gb_month, 2)
                age = snap["StartTime"].strftime("%Y-%m-%d")
                findings.append(
                    Finding(
                        check_id=self.id,
                        resource_id=snap["SnapshotId"],
                        region=region,
                        reason=(
                            f"{size} GiB snapshot from {age} is older than "
                            f"{_images.MIN_AGE_DAYS} days and no AMI uses it"
                        ),
                        recommendation=(
                            "Confirm it is not needed for restore or compliance, then delete it. "
                            "Snapshots bill for changed blocks only, so the saving is at most "
                            "this figure."
                        ),
                        monthly_cost_usd=cost,
                        estimated_savings_usd=cost,
                        confidence="low",
                    )
                )
        return findings
