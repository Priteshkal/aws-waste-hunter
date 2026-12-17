"""Registry of built-in checks."""

from __future__ import annotations

from aws_waste_hunter.checks.ami_unused import UnusedAmis
from aws_waste_hunter.checks.base import Check
from aws_waste_hunter.checks.ebs_gp2 import Gp2ToGp3
from aws_waste_hunter.checks.ebs_unattached import UnattachedEbsVolumes
from aws_waste_hunter.checks.ec2_idle import IdleEc2Instances
from aws_waste_hunter.checks.ecr_old_images import OldUntaggedEcrImages
from aws_waste_hunter.checks.eip_unassociated import UnassociatedElasticIps
from aws_waste_hunter.checks.lb_idle import IdleLoadBalancers
from aws_waste_hunter.checks.log_retention import LogGroupsWithoutRetention
from aws_waste_hunter.checks.nat_idle import IdleNatGateways
from aws_waste_hunter.checks.s3_multipart_stale import StaleMultipartUploads
from aws_waste_hunter.checks.snapshot_old import OldSnapshots


def all_checks() -> list[Check]:
    return [
        UnattachedEbsVolumes(),
        Gp2ToGp3(),
        UnassociatedElasticIps(),
        LogGroupsWithoutRetention(),
        IdleNatGateways(),
        IdleLoadBalancers(),
        OldSnapshots(),
        UnusedAmis(),
        IdleEc2Instances(),
        StaleMultipartUploads(),
        OldUntaggedEcrImages(),
    ]
