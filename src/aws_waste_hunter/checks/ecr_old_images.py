"""Untagged ECR images nobody can pull by name still bill for storage."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, ClassVar

from aws_waste_hunter.metrics import MetricBudget
from aws_waste_hunter.models import Finding
from aws_waste_hunter.pricing import PriceBook
from aws_waste_hunter.readonly import client

MIN_AGE_DAYS = 30
_GIB = 1024**3
# Multi-arch tags point at an index, and the images behind it show up untagged.
_INDEX_TYPES = (
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
)


class OldUntaggedEcrImages:
    id: ClassVar[str] = "ecr-old-images"
    required_actions: ClassVar[tuple[str, ...]] = (
        "ecr:DescribeRepositories",
        "ecr:DescribeImages",
    )

    def run(
        self,
        session: Any,
        region: str,
        prices: PriceBook,
        budget: MetricBudget | None = None,
    ) -> list[Finding]:
        ecr = client(session, "ecr", region)
        cutoff = datetime.now(timezone.utc) - timedelta(days=MIN_AGE_DAYS)
        findings: list[Finding] = []
        for page in ecr.get_paginator("describe_repositories").paginate():
            for repo in page["repositories"]:
                name = repo["repositoryName"]
                images = [
                    img
                    for p in ecr.get_paginator("describe_images").paginate(repositoryName=name)
                    for img in p["imageDetails"]
                ]
                if any(i.get("imageManifestMediaType") in _INDEX_TYPES for i in images):
                    continue  # cannot tell index children from orphans without reading manifests
                old = [i for i in images if not i.get("imageTags") and i["imagePushedAt"] <= cutoff]
                if not old:
                    continue
                gib = sum(i.get("imageSizeInBytes", 0) for i in old) / _GIB
                cost = round(gib * prices.ecr_gb_month, 2)
                findings.append(
                    Finding(
                        check_id=self.id,
                        resource_id=name,
                        region=region,
                        reason=(
                            f"{len(old)} untagged image(s) pushed over {MIN_AGE_DAYS} days ago, "
                            f"{gib:.2f} GiB"
                        ),
                        recommendation=(
                            "Add a lifecycle policy that expires untagged images, or delete them."
                        ),
                        monthly_cost_usd=cost,
                        estimated_savings_usd=cost,
                        confidence="medium",
                    )
                )
        return findings
