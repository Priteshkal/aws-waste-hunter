<div align="center">

<img src="docs/assets/banner.svg" alt="aws-waste-hunter: read-only AWS waste scanner that speaks dollars" width="100%">

[![CI](https://github.com/Priteshkal/aws-waste-hunter/actions/workflows/ci.yml/badge.svg)](https://github.com/Priteshkal/aws-waste-hunter/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/aws-waste-hunter?logo=pypi&logoColor=white)](https://pypi.org/project/aws-waste-hunter/)
[![Python](https://img.shields.io/pypi/pyversions/aws-waste-hunter?logo=python&logoColor=white)](https://pypi.org/project/aws-waste-hunter/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Release](https://img.shields.io/github/v/release/Priteshkal/aws-waste-hunter?logo=github)](https://github.com/Priteshkal/aws-waste-hunter/releases)

![Read-only](https://img.shields.io/badge/AWS%20access-read--only-brightgreen)
![Telemetry](https://img.shields.io/badge/telemetry-none-brightgreen)
![Checks](https://img.shields.io/badge/checks-11-informational)
![Status](https://img.shields.io/badge/status-alpha-orange)
![Types](https://img.shields.io/badge/mypy-strict-blue)
![Lint](https://img.shields.io/badge/lint-ruff%20%2B%20bandit-blue)

**[Quick start](#quick-start)** ·
**[Checks](#checks)** ·
**[Security model](#security-model)** ·
**[Docs](#documentation)** ·
**[Roadmap](#roadmap)** ·
**[Helyx IT](https://helyxit.com)**

</div>

---

`aws-waste-hunter` scans your AWS accounts for resources that cost money and do nothing, and
tells you **how many dollars** you can save. It runs on your machine, can only read, and you
can audit all of it in an afternoon.

## Why this one

| | |
|---|---|
| 🔒 **It cannot change your account** | Every AWS call is `Describe*`, `List*` or `Get*`, enforced in code, in tests and in the IAM policy you attach |
| 🏠 **It stays on your machine** | No SaaS, no agent, no telemetry. A test fails if the source imports a network module |
| 📖 **You can read all of it** | Small codebase, one runtime dependency (`boto3`), published least-privilege IAM policy |
| 💵 **It speaks dollars** | Each finding has a monthly cost and a savings estimate from the live AWS Price List API |
| 🌍 **It scales out safely** | All regions and many accounts in parallel, with a hard cap on CloudWatch spend |

## Quick start

```bash
pipx install aws-waste-hunter

aws-waste-hunter scan --region us-east-1 --profile my-sso-profile
```

Other ways to run it:

<details>
<summary>Docker</summary>

```bash
docker build -t aws-waste-hunter .
docker run --rm -v ~/.aws:/home/scanner/.aws:ro \
  aws-waste-hunter scan --region us-east-1 --profile my-sso-profile
```
</details>

<details>
<summary>From source, with hash-pinned dependencies</summary>

```bash
git clone https://github.com/Priteshkal/aws-waste-hunter && cd aws-waste-hunter
pip install --require-hashes --no-deps -r requirements.lock
pip install --no-deps .
```
</details>

Create a scanning role with only the permissions it needs:
[`iam/policy.json`](iam/policy.json) is the whole list (20 read-only actions, no wildcards).

## What you get

Everything below is real scanner output from a fake AWS account (served by
[moto](https://github.com/getmoto/moto), seeded with deliberate waste, nothing real involved).
Reproduce it with `python tests/sandbox/moto_sandbox.py --format md`.

```text
$ aws-waste-hunter scan --regions us-east-1,eu-west-1 --format md
```

**Estimated monthly savings: $366.62** (estimates, not a quote)

Pricing: us-east-1: `offline-us-east-1-list-price`; eu-west-1: `offline-us-east-1-list-price`

| Account | Region | Check | Resource | Reason | Cost/mo | Savings/mo | Confidence |
|---|---|---|---|---|---:|---:|---|
| 123456789012 | us-east-1 | ebs-unattached | `vol-5818ea2262532f539` | 1000 GiB gp3 volume is not attached | $80.00 | $80.00 | high |
| 123456789012 | us-east-1 | ec2-idle | `i-8d5eb4ce905966615` | t3.large instance peaked at under 5% CPU and moved under 35 MB in the last 7 days; about $60.74/month | $60.74 | $60.74 | medium |
| 123456789012 | us-east-1 | ebs-unattached | `vol-e3fecf9567992f84e` | 500 GiB gp3 volume is not attached | $40.00 | $40.00 | high |
| 123456789012 | us-east-1 | ebs-gp2-to-gp3 | `vol-060fee2b24d193c6f` | 2000 GiB gp2 volume could be gp3 | $200.00 | $40.00 | medium |
| 123456789012 | us-east-1 | nat-idle | `nat-c181ae7449c5dfd57` | NAT gateway moved 0 bytes in the last 7 days | $32.85 | $32.85 | medium |
| 123456789012 | eu-west-1 | nat-idle | `nat-d5fa5af86680108d1` | NAT gateway moved 0 bytes in the last 7 days | $32.85 | $32.85 | medium |
| 123456789012 | eu-west-1 | ebs-unattached | `vol-687548fc1fe779ffd` | 200 GiB gp2 volume is not attached | $20.00 | $20.00 | high |
| 123456789012 | us-east-1 | lb-idle | `staging-api-alb` | application load balancer received no traffic in the last 7 days | $16.43 | $16.43 | medium |
| 123456789012 | us-east-1 | lb-idle | `batch-ingest-nlb` | network load balancer received no traffic in the last 7 days | $16.43 | $16.43 | medium |
| 123456789012 | us-east-1 | snapshot-old | `snap-2d95fd8f82c7e06d7` | 300 GiB snapshot from 2026-09-08 is older than 90 days and no AMI uses it | $15.00 | $15.00 | low |
| 123456789012 | us-east-1 | eip-unassociated | `eipalloc-f229d9a93a1e84f9a` | Elastic IP is allocated but not associated | $3.65 | $3.65 | high |
| 123456789012 | us-east-1 | eip-unassociated | `eipalloc-49d8f333f69ecfe93` | Elastic IP is allocated but not associated | $3.65 | $3.65 | high |
| 123456789012 | eu-west-1 | eip-unassociated | `eipalloc-2df5a7ca84754aaac` | Elastic IP is allocated but not associated | $3.65 | $3.65 | high |
| 123456789012 | us-east-1 | ami-unused | `ami-3c2633208ec517ede` | AMI created 2026-09-08 is older than 90 days and no instance uses it; 1 snapshot(s), 15 GiB | $0.75 | $0.75 | low |
| 123456789012 | us-east-1 | ebs-gp2-to-gp3 | `vol-29439e77feb1a179b` | 8 GiB gp2 volume could be gp3 | $0.80 | $0.16 | medium |
| 123456789012 | us-east-1 | ebs-gp2-to-gp3 | `vol-f0d599747dbdf42b5` | 8 GiB gp2 volume could be gp3 | $0.80 | $0.16 | medium |
| 123456789012 | us-east-1 | ebs-gp2-to-gp3 | `vol-ad69d153b834d0175` | 8 GiB gp2 volume could be gp3 | $0.80 | $0.16 | medium |
| 123456789012 | us-east-1 | ecr-old-images | `api` | 3 untagged image(s) pushed over 30 days ago, 1.40 GiB | $0.14 | $0.14 | medium |
| 123456789012 | us-east-1 | logs-no-retention | `/app/payments/prod` | Log group never expires (0.00 GiB stored) | $0.00 | n/a | low |
| 123456789012 | us-east-1 | logs-no-retention | `/ecs/worker` | Log group never expires (0.00 GiB stored) | $0.00 | n/a | low |
| 123456789012 | us-east-1 | s3-multipart-stale | `media-uploads` | 1 incomplete multipart upload(s) older than 7 days, the oldest from 2010-11-10 | $0.00 | n/a | low |

The same scan as JSON (`--format json`), trimmed to one finding:

```json
{
  "total_estimated_monthly_savings_usd": 366.62,
  "findings": [
    {
      "check_id": "ecr-old-images",
      "resource_id": "api",
      "region": "us-east-1",
      "reason": "3 untagged image(s) pushed over 30 days ago, 1.40 GiB",
      "recommendation": "Add a lifecycle policy that expires untagged images, or delete them.",
      "monthly_cost_usd": 0.14,
      "estimated_savings_usd": 0.14,
      "confidence": "medium",
      "account_id": "123456789012"
    }
  ]
}
```

Full example: [sample report](docs/sample-report.md).

## How it works

```mermaid
flowchart LR
    A[Your credentials<br/>profile / SSO / role] --> B{Read-only guard<br/>Describe · List · Get}
    B --> C[Regions x accounts<br/>in parallel]
    C --> D[11 checks]
    P[AWS Price List API<br/>24h cache] --> D
    M[CloudWatch metrics<br/>hard cost cap] --> D
    D --> E[Report<br/>Markdown or JSON<br/>written 0600]
```

1. **Credentials** come from the standard AWS chain, or an assumed read-only role per account.
2. **The guard** sits in front of every AWS call and refuses anything that is not a read.
3. **Checks** run per account and region in parallel; a failing check is reported, never hidden.
4. **Pricing** is looked up per region and sanity-checked against an offline reference.
5. **The report** is written locally with private permissions.

## Checks

| Check | Finds | Confidence |
|---|---|---|
| `ebs-unattached` | EBS volumes not attached to anything | high |
| `ebs-gp2-to-gp3` | In-use gp2 volumes that could be gp3 (about 20% cheaper) | medium |
| `eip-unassociated` | Elastic IPs allocated but not associated | high |
| `logs-no-retention` | CloudWatch log groups that never expire | low (no savings figure) |
| `nat-idle` | NAT gateways that moved 0 bytes in 7 days | medium |
| `lb-idle` | ALBs and NLBs with no traffic in 7 days | medium |
| `snapshot-old` | Snapshots older than 90 days that no AMI uses | low |
| `ec2-idle` | Running instances with peak CPU under 5% and almost no network for 7 days | medium |
| `s3-multipart-stale` | Buckets holding incomplete multipart uploads older than 7 days | low |
| `ecr-old-images` | ECR repos with untagged images older than 30 days | medium |
| `ami-unused` | AMIs older than 90 days that no instance uses, with their snapshots | low |

Details, IAM actions and caveats for each check: **[docs/checks.md](docs/checks.md)**.

A check that fails (for example a missing permission) is listed in the report and the exit
code is `1`. It is never silently skipped.

## Multiple regions and accounts

```bash
aws-waste-hunter scan --all-regions                         # every enabled region, in parallel
aws-waste-hunter scan --regions us-east-1,eu-west-1 --format json --output report.json

# Other accounts: assume a read-only role in each
aws-waste-hunter scan --all-regions \
  --role-arn arn:aws:iam::222222222222:role/aws-waste-hunter-scanner \
  --external-id "$WASTE_HUNTER_EXTERNAL_ID"
```

A Terraform module creates the cross-account role with an ExternalId requirement. Setup,
sequence diagram and safety notes: **[docs/cross-account.md](docs/cross-account.md)**. All
options and exit codes: **[docs/cli.md](docs/cli.md)**.

## Pricing

Prices come from the AWS Price List API per region, are cached for 24 hours, and fall back to
an offline us-east-1 list-price table if the lookup fails. Every report states which source
was used. Live and cached values must be positive and within 0.25x-4x of the reference, so a
bad parse or a tampered cache cannot inflate your numbers. NAT gateway and load balancer
figures use us-east-1 list prices. Amounts are estimates, not quotes.

## Security model

| Risk | How it is handled |
|---|---|
| The tool modifies your account | Guard allows only `Describe`, `List`, `Get` and exact `AssumeRole`; a CI test fails on any mutating call; the IAM policy has no write actions; proven against a real policy-only role |
| A check needs a permission not in the policy | A test fails if any check's required actions are missing from `iam/policy.json` |
| Data leaves your machine | No telemetry; a test fails if the source imports a network or subprocess module; credentials are never stored, logged or sent |
| Confused deputy on cross-account roles | ExternalId required; credentials last 1 hour and stay in memory |
| Malicious resource names in reports | Names and tags are escaped when rendering |
| Poisoned prices | Sanity band and a private (`0600`) cache; the source is printed in every report |
| The scan itself costs money | Metric queries are charged to a hard budget before each call |
| Supply chain | One runtime dependency, hash-pinned lockfile, `pip-audit`, gitleaks, Actions pinned to commit SHAs, Dependabot, PyPI trusted publishing |

Read the full **[threat model](THREAT_MODEL.md)**. To report a vulnerability, see
**[SECURITY.md](SECURITY.md)**.

## Documentation

| Page | Contents |
|---|---|
| [docs/checks.md](docs/checks.md) | Every check: logic, savings, confidence, IAM actions, caveats |
| [docs/cli.md](docs/cli.md) | All options, exit codes, examples |
| [docs/cross-account.md](docs/cross-account.md) | Scanning many accounts with assumed roles |
| [docs/sample-report.md](docs/sample-report.md) | What a report looks like |
| [THREAT_MODEL.md](THREAT_MODEL.md) | Assets, threats and controls |
| [terraform/scanner-role](terraform/scanner-role) | Terraform module for the scanning role |

## Roadmap

| Status | Item |
|---|---|
| ✅ Available | Eleven checks, live pricing, all regions in parallel, cross-account roles, Terraform role module, Docker image, PyPI releases |
| 🚧 Next | `--redact` for shareable reports; Organizations account discovery; more checks (idle RDS, S3 lifecycle rules) |
| 🗓 Planned | GitHub Action and GitLab component; signed container images; optional AI summary (never detects, never acts) |

## Pro (planned)

The open-source scanner finds the mechanical waste. **Pro** is where it becomes a savings
program. These features are on the roadmap and are **not available yet**.

<details>
<summary>See the planned Pro features</summary>

**Find more, across everything**
- **Org-wide scans.** Cross-account scanning works today with `--role-arn`; Pro adds automatic
  discovery of every account in your AWS Organization.
- **More metric-based idle detection.** Idle EC2 and RDS, the waste that metadata alone can't
  show, still under a hard cost cap.
- **EKS right-sizing.** Requests versus real usage from Datadog or Prometheus, plus the
  autoscaler blockers that keep nodes alive. The same playbook behind a 70%+ node reduction.
- **Commitment review.** Savings Plans and Reserved Instance coverage, usually the biggest lever.

**Fix it safely**
- **Fix-as-code merge requests.** Generates the Terraform or CLI change as a GitLab or GitHub
  MR for a human to review. It never applies anything itself.
- **Terraform cost guard.** Estimates the monthly cost of every `terraform plan` and flags
  expensive patterns before they merge.
- **Suppressions with expiry.** Accept a finding per resource or tag, with an owner and a
  review date, kept as policy-as-code in your repo.

**Prove the savings**
- **Trend history and scheduled scans.** Weekly digests to Slack or email and a running total
  of dollars saved.
- **AI prioritization in your own account.** Ranks findings by effort versus payoff using
  Bedrock or a local model. The AI only summarizes: it never detects and never acts.
- **Export anywhere.** SARIF, CSV and Jira.
</details>

### Don't want to run it yourself?
[Helyx IT](https://helyxit.com) does manual, expert-led AWS reviews with a **guaranteed 15%
savings**, and goes where automation can't: architecture, data-transfer design and commitment
strategy. [Book a call](https://helyxit.com).

## FAQ

<details>
<summary>Can it delete or change anything?</summary>

No. The guard refuses every operation except `Describe`, `List`, `Get` and the exact
`sts:AssumeRole`, and the IAM policy you attach has no write actions. Tests enforce both.
</details>

<details>
<summary>Does any data leave my machine?</summary>

The scanner only talks to AWS endpoints. There is no telemetry, and reports are written to
local files with `0600` permissions. Nothing is uploaded anywhere.
</details>

<details>
<summary>What does a scan cost?</summary>

EC2, ELB, Logs and Price List calls are free. The metric-based checks use CloudWatch
`GetMetricData`, about $0.01 per 1,000 metrics; the default cap of 200 per account and region
is about $0.002. Lower it with `--max-metrics`.
</details>

<details>
<summary>How accurate are the savings?</summary>

They are estimates from list prices. They cannot see your discounts, Savings Plans or
Reserved Instances. Confidence is shown per finding, and a human should confirm before
deleting anything.
</details>

<details>
<summary>Why was a new load balancer or NAT gateway not flagged?</summary>

Metric checks only judge resources older than 7 days, because younger ones have no history.
</details>

## Develop

```bash
python3.13 -m venv ~/.venvs/aws-waste-hunter && source ~/.venvs/aws-waste-hunter/bin/activate
pip install -e ".[dev]"
ruff check . && mypy src && pytest
```

Tests use [moto](https://github.com/getmoto/moto) and canned Price List responses; no AWS
account or credentials are needed. Every change goes through a pull request with CI (tests on
Python 3.10, 3.12 and 3.13, ruff, mypy strict, pip-audit, gitleaks, a Docker build).

## License

[Apache-2.0](LICENSE) · Built by [Helyx IT](https://helyxit.com)
