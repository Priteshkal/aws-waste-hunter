"""Shared helpers for the snapshot and AMI checks."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

# Anything newer than this is never reported: recent backups and images are normal.
MIN_AGE_DAYS = 90


def cutoff() -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=MIN_AGE_DAYS)


def own_images(ec2: Any, account_id: str) -> list[dict[str, Any]]:
    """AMIs owned by this account (describe_images has no paginator)."""
    return list(ec2.describe_images(Owners=[account_id])["Images"])


def image_snapshots(image: dict[str, Any]) -> list[tuple[str, int]]:
    """(snapshot id, size in GiB) for each EBS mapping of an AMI."""
    out: list[tuple[str, int]] = []
    for mapping in image.get("BlockDeviceMappings", []):
        ebs = mapping.get("Ebs") or {}
        if ebs.get("SnapshotId"):
            out.append((ebs["SnapshotId"], int(ebs.get("VolumeSize", 0))))
    return out
