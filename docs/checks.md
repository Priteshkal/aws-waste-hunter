# Checks

Every check is read-only. Its required IAM actions are listed here and must appear in
[`iam/policy.json`](../iam/policy.json); a test fails if they drift apart.

| ID | What it finds | How it decides | Savings | Confidence | IAM actions |
|---|---|---|---|---|---|
| `ebs-unattached` | EBS volumes not attached to anything | `State` is `available` | Full monthly volume cost | high | `ec2:DescribeVolumes` |
| `ebs-gp2-to-gp3` | In-use gp2 volumes | gp2 volumes that are attached | gp2 price minus gp3 price (about 20%) | medium | `ec2:DescribeVolumes` |
| `eip-unassociated` | Elastic IPs allocated but unused | No association, instance or network interface | Idle public IPv4 price (about $3.65/month in us-east-1) | high | `ec2:DescribeAddresses` |
| `logs-no-retention` | CloudWatch log groups that never expire | No `retentionInDays` | Not estimated: depends on the retention you choose | low | `logs:DescribeLogGroups` |
| `nat-idle` | NAT gateways carrying no traffic | `BytesOutToDestination` + `BytesInFromSource` sum to 0 over 7 days; gateway older than 7 days | Full hourly cost (list price) | medium | `ec2:DescribeNatGateways`, `cloudwatch:GetMetricData` |
| `lb-idle` | ALBs and NLBs with no traffic | `ProcessedBytes` sums to 0 over 7 days; balancer older than 7 days | Full hourly cost (list price) | medium | `elasticloadbalancing:DescribeLoadBalancers`, `cloudwatch:GetMetricData` |
| `snapshot-old` | EBS snapshots nothing seems to need | Completed, owned by you, older than 90 days, not behind any of your AMIs, not managed by AWS Backup | Snapshot size times $0.05/GB-month, an upper bound | low | `ec2:DescribeSnapshots`, `ec2:DescribeImages`, `sts:GetCallerIdentity` |
| `ami-unused` | AMIs nobody launches | Available, owned by you, older than 90 days, no instance in the region (any state) uses it | Size of its EBS snapshots times $0.05/GB-month, an upper bound | low | `ec2:DescribeImages`, `ec2:DescribeInstances`, `sts:GetCallerIdentity` |
| `ec2-idle` | Running instances that look unused | Launched over 7 days ago, not in an Auto Scaling group, peak daily CPU under 5% and under 35 MB network in plus out over 7 days | Full monthly on-demand price (Linux, us-east-1 list price); none for Windows or types not in the built-in table | medium | `ec2:DescribeInstances`, `cloudwatch:GetMetricData` |
| `s3-multipart-stale` | Buckets with abandoned multipart uploads | Incomplete uploads started over 7 days ago | None: part sizes need `s3:ListMultipartUploadParts`, which is not requested | low | `s3:ListAllMyBuckets`, `s3:ListBucketMultipartUploads` |
| `ecr-old-images` | ECR storage nobody can pull by name | Untagged images pushed over 30 days ago, in repos with no multi-arch image index | Image size times $0.10/GB-month (list price) | medium | `ecr:DescribeRepositories`, `ecr:DescribeImages` |

## Notes on each check
- **`ebs-gp2-to-gp3`** only reports volumes in use. Unattached gp2 volumes are covered by
  `ebs-unattached`, so nothing is counted twice.
- **`snapshot-old` and `ami-unused`** are low confidence on purpose. Snapshots bill for changed
  blocks only, so the figure is a ceiling, not a forecast. An AMI can also be used by a launch
  template, an Auto Scaling group or another account, none of which the scanner can see.
  Snapshots behind any AMI are left to `ami-unused`, so nothing is counted twice. AWS Backup
  recovery points and archive-tier snapshots are skipped.
- **`logs-no-retention`** has no savings figure on purpose: the right retention depends on your
  compliance needs.
- **`ec2-idle`** uses the peak, not the average, so a nightly batch job keeps an instance off the
  list. Each instance costs 3 metric queries. It reports the instance type and leaves the
  decision to you: stopping, terminating or moving to a smaller type are all valid. Windows
  instances and types outside the price table are listed with no dollar figure.
- **`s3-multipart-stale`** reports one finding per bucket, in the bucket's own region. The fix
  is a lifecycle rule that aborts incomplete uploads; the scanner never reads object data.
- **`ecr-old-images`** skips any repository that holds a multi-arch image index, because the
  images behind an index show up untagged and cannot be told from orphans without reading
  manifests. Tagged images are never reported.
- **Metric checks (`nat-idle`, `lb-idle`)** never judge a resource younger than the 7-day
  window, because it has no history yet. They use `ProcessedBytes` for load balancers because
  balancers that answer with fixed responses or redirects publish no `RequestCount` (found by
  testing against a real account).
- **Metric cost cap.** CloudWatch bills about $0.01 per 1,000 metrics requested. Each query is
  charged against `--max-metrics` (default 200 per account and region, about $0.002) *before*
  it is made. When the cap is reached the check stops, keeps what it found, and reports an
  error.
- **Dollar figures for metric checks and snapshots** use us-east-1 list prices, so treat them as estimates.

## What is not covered (yet)
Idle RDS, S3 lifecycle gaps, Savings Plans and
Reserved Instance coverage, and EKS right-sizing. See the roadmap in the README.
