"""Running EC2 instances with a quiet CPU and almost no network for a week."""

from __future__ import annotations

from typing import Any, ClassVar

from aws_waste_hunter.metrics import (
    LOOKBACK_DAYS,
    MetricBudget,
    MetricBudgetExceeded,
    lookback_start,
    sum_metrics,
)
from aws_waste_hunter.models import Finding
from aws_waste_hunter.pricing import PriceBook
from aws_waste_hunter.readonly import client

MAX_CPU_PERCENT = 5.0  # peak daily CPU over the window
MAX_NETWORK_BYTES = 5_000_000 * LOOKBACK_DAYS  # in + out; background OS chatter stays below this
_ASG_TAG = "aws:autoscaling:groupName"  # the group would just replace it


class IdleEc2Instances:
    id: ClassVar[str] = "ec2-idle"
    required_actions: ClassVar[tuple[str, ...]] = (
        "ec2:DescribeInstances",
        "cloudwatch:GetMetricData",
    )

    def run(
        self,
        session: Any,
        region: str,
        prices: PriceBook,
        budget: MetricBudget | None = None,
    ) -> list[Finding]:
        budget = budget or MetricBudget()
        ec2 = client(session, "ec2", region)
        cutoff = lookback_start()
        instances = [
            inst
            for page in ec2.get_paginator("describe_instances").paginate(
                Filters=[{"Name": "instance-state-name", "Values": ["running"]}]
            )
            for res in page["Reservations"]
            for inst in res["Instances"]
            # Only judge instances that ran for the whole window, outside Auto Scaling groups.
            if inst["LaunchTime"] <= cutoff
            and all(t["Key"] != _ASG_TAG for t in inst.get("Tags", []))
        ]
        findings: list[Finding] = []
        for inst in instances:
            dims = [{"Name": "InstanceId", "Value": inst["InstanceId"]}]
            try:
                cpu = sum_metrics(
                    session,
                    region,
                    budget,
                    {"cpu": ("AWS/EC2", "CPUUtilization", dims)},
                    stat="Maximum",
                )["cpu"]
                net = sum_metrics(
                    session,
                    region,
                    budget,
                    {m: ("AWS/EC2", m, dims) for m in ("NetworkIn", "NetworkOut")},
                )
            except MetricBudgetExceeded as exc:
                raise MetricBudgetExceeded(str(exc), findings) from exc
            if cpu >= MAX_CPU_PERCENT or sum(net.values()) >= MAX_NETWORK_BYTES:
                continue
            kind = inst["InstanceType"]
            # The table holds Linux prices; Windows costs more, so give no figure.
            cost = None if inst.get("Platform") == "windows" else prices.ec2_monthly(kind)
            priced = f"; about ${cost:.2f}/month" if cost is not None else "; price not in table"
            findings.append(
                Finding(
                    check_id=self.id,
                    resource_id=inst["InstanceId"],
                    region=region,
                    reason=(
                        f"{kind} instance peaked at under {MAX_CPU_PERCENT:g}% CPU and moved "
                        f"under {MAX_NETWORK_BYTES // 1_000_000} MB in the last "
                        f"{LOOKBACK_DAYS} days{priced}"
                    ),
                    recommendation=(
                        "Confirm no scheduled job or standby role needs it, then stop or "
                        "terminate it, or move to a smaller type."
                    ),
                    monthly_cost_usd=cost or 0.0,
                    estimated_savings_usd=cost,
                    confidence="medium",
                )
            )
        return findings
