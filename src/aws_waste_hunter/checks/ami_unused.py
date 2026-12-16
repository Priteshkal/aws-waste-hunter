"""Old AMIs that no instance in the region uses, and the snapshots behind them."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar

from aws_waste_hunter.accounts import account_id_of
from aws_waste_hunter.checks import _images
from aws_waste_hunter.metrics import MetricBudget
from aws_waste_hunter.models import Finding
from aws_waste_hunter.pricing import PriceBook
from aws_waste_hunter.readonly import client


class UnusedAmis:
    id: ClassVar[str] = "ami-unused"
    required_actions: ClassVar[tuple[str, ...]] = (
        "ec2:DescribeImages",
        "ec2:DescribeInstances",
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
        cutoff = _images.cutoff()
        images = []
        for image in _images.own_images(ec2, account_id_of(session)):
            created = _created(image)
            if image.get("State") == "available" and created is not None and created <= cutoff:
                images.append(image)
        if not images:
            return []
        in_use = {
            inst["ImageId"]
            for page in ec2.get_paginator("describe_instances").paginate()
            for res in page["Reservations"]
            for inst in res["Instances"]
        }
        findings: list[Finding] = []
        for image in images:
            snaps = _images.image_snapshots(image)
            gib = sum(size for _, size in snaps)
            if image["ImageId"] in in_use or gib == 0:  # instance-store AMIs cost nothing
                continue
            cost = round(gib * prices.snapshot_gb_month, 2)
            created = _created(image)
            when = created.strftime("%Y-%m-%d") if created else "unknown date"
            findings.append(
                Finding(
                    check_id=self.id,
                    resource_id=image["ImageId"],
                    region=region,
                    reason=(
                        f"AMI created {when} is older than {_images.MIN_AGE_DAYS} days and no "
                        f"instance uses it; {len(snaps)} snapshot(s), {gib} GiB"
                    ),
                    recommendation=(
                        "Check launch templates, Auto Scaling groups and other accounts that "
                        "may use it, then deregister it and delete its snapshots. Snapshots bill "
                        "for changed blocks only, so the saving is at most this figure."
                    ),
                    monthly_cost_usd=cost,
                    estimated_savings_usd=cost,
                    confidence="low",
                )
            )
        return findings


def _created(image: dict[str, Any]) -> datetime | None:
    raw = image.get("CreationDate")
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return None
