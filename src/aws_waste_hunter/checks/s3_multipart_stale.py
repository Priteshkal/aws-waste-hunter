"""Incomplete S3 multipart uploads keep their stored parts, and bill for them, until aborted."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, ClassVar

from aws_waste_hunter.metrics import MetricBudget
from aws_waste_hunter.models import Finding
from aws_waste_hunter.pricing import PriceBook
from aws_waste_hunter.readonly import client

MIN_AGE_DAYS = 7


class StaleMultipartUploads:
    id: ClassVar[str] = "s3-multipart-stale"
    required_actions: ClassVar[tuple[str, ...]] = (
        "s3:ListAllMyBuckets",
        "s3:ListBucketMultipartUploads",
    )

    def run(
        self,
        session: Any,
        region: str,
        prices: PriceBook,
        budget: MetricBudget | None = None,
    ) -> list[Finding]:
        s3 = client(session, "s3", region)
        cutoff = datetime.now(timezone.utc) - timedelta(days=MIN_AGE_DAYS)
        findings: list[Finding] = []
        # BucketRegion keeps each bucket to the one region pass that owns it.
        for bucket in s3.list_buckets(BucketRegion=region)["Buckets"]:
            old = [
                u
                for page in s3.get_paginator("list_multipart_uploads").paginate(
                    Bucket=bucket["Name"]
                )
                for u in page.get("Uploads", [])
                if u["Initiated"] <= cutoff
            ]
            if not old:
                continue
            oldest = min(u["Initiated"] for u in old).strftime("%Y-%m-%d")
            findings.append(
                Finding(
                    check_id=self.id,
                    resource_id=bucket["Name"],
                    region=region,
                    reason=(
                        f"{len(old)} incomplete multipart upload(s) older than {MIN_AGE_DAYS} "
                        f"days, the oldest from {oldest}"
                    ),
                    recommendation=(
                        "Add a lifecycle rule that aborts incomplete multipart uploads after "
                        f"{MIN_AGE_DAYS} days. No dollar figure: part sizes need "
                        "s3:ListMultipartUploadParts, which the scanner does not request."
                    ),
                    monthly_cost_usd=0.0,
                    estimated_savings_usd=None,
                    confidence="low",
                )
            )
        return findings
