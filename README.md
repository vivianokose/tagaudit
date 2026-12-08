# `tagaudit`: AWS EC2 Cost & Governance CLI

A lightweight, CI/CD-ready command-line tool built with Python (`boto3`, `typer`, `rich`) that audits live AWS EC2 instances in a region for mandatory ownership and FinOps tags (`Project`, `Owner`, `CostCenter`) and exits with code `1` on violations to fail non-compliant pipelines.

---

## Problem Statement

Untagged AWS EC2 instances quickly create orphaned cloud spend, unclear service ownership, and broken cost-allocation reporting. Manual console audits do not scale across environments, and passive dashboards fail to block non-compliant infrastructure before it persists in production.

**Goal:** Build a fast, read-only CLI governance gate that scans live EC2 instances using `boto3` paginators, renders clear compliance tables via `rich`, and enforces tag policies in CI/CD pipelines through deterministic POSIX exit codes (`0`, `1`, `2`).

---

## Architecture & Sample Output

> **Execution Flow:** `CLI Invocation (uv / typer)` -> `Paginated AWS EC2 Discovery (boto3)` -> `Terminated Instance Filter & Tag Evaluator` -> `Rich Table Output` -> `CI/CD Exit Code Gate (0, 1, or 2)`

    $ tagaudit ec2 --region us-east-1
                      EC2 tag audit: us-east-1
    ┏━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┓
    ┃ Instance ID         ┃ Name             ┃ Missing tags ┃
    ┡━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━┩
    │ i-0abc123def4567890 │ tagaudit-target  │ Owner        │
    └─────────────────────┴──────────────────┴──────────────┘

### Deterministic CI/CD Exit Codes

| Exit Code | Meaning |
|---|---|
| `0` | Every live instance has all required tags (or no live instances exist) |
| `1` | At least one live instance is missing a required tag |
| `2` | The AWS API call failed (invalid credentials, missing permissions, or invalid region) |

---

## Install & Run

Requires **Python 3.12+**, [uv](https://docs.astral.sh/uv/), and configured AWS credentials (standard AWS CLI environment variables or profile).

    git clone https://github.com/vivianokose/tagaudit.git
    cd tagaudit
    uv sync
    uv run tagaudit ec2 --region us-east-1

Specify custom required tags by repeating `-r`:

    uv run tagaudit ec2 -r Project -r Owner -r CostCenter

---

## How It Is Built

| Component | Tool | Engineering Rationale |
|---|---|---|
| Project & Dependencies | `uv`, `pyproject.toml`, `uv.lock` | Single manifest with deterministic lockfile pinning exact dependency versions |
| CLI & Terminal UI | `typer` + `rich` | Typed CLI options, `--help` documentation, and clean terminal compliance tables |
| AWS SDK | `boto3` with paginators | Safely handles AWS accounts with more EC2 instances than fit in a single API page |
| Linting & Formatting | `ruff` | Unified, fast static linting and code formatting |
| Static Type Checking | `mypy --strict` + `boto3-stubs` | Catches AWS response schema and field-name mismatches before runtime |
| Unit Testing | `pytest` + `unittest.mock` | Mocked AWS responses test pagination, filtering, and exit codes with zero cloud spend |
| Continuous Integration | GitHub Actions | Automated `ruff`, `mypy --strict`, and `pytest` checks on every push and pull request |

### Repository Layout

    src/tagaudit/
      audit.py   # Queries AWS EC2 via boto3 paginators and evaluates tag compliance
      cli.py     # Typer CLI entrypoint: flags, Rich table rendering, and exit codes
    tests/
      test_audit.py

The core AWS audit logic (`audit.py`) is decoupled from the CLI layer (`cli.py`) so compliance rules can be unit-tested independently.

---

## Security & Reliability Decisions

* **Read-Only Least-Privilege IAM:** Requires only `ec2:DescribeInstances` and nothing else, preventing any accidental modification or termination of cloud infrastructure.
* **Production Edge-Case Hardening (Bugs Fixed from Initial Lab):**
  * **Mutable Default Argument Fix:** Replaced the Python mutable list default (`required=["Project", ...]`) with `None` and an immutable constant so repeated calls never share state.
  * **Accurate Violation Filtering:** Fixed flawed logic that only printed `"No tag violations"` when zero instances existed and miscounted compliant instances as violations; violations are now filtered first with distinct output messages per state.
  * **Strict Type Stubs & Dependencies:** Added `boto3` and `boto3-stubs` directly to `pyproject.toml` so `mypy --strict` passes cleanly in CI.
  * **Terminated Instance Exclusion:** Filtered out `terminated` instances (which AWS EC2 APIs continue returning for roughly an hour after termination) to eliminate false-positive pipeline failures.

---

## Development & Verification

Run formatting, static type verification, and unit tests locally:

    uv run ruff check .
    uv run ruff format .
    uv run mypy src
    uv run pytest

---

## Author & Portfolio Context

Built by **Vivian Chiamaka Okose**, DevOps & Cloud Infrastructure Engineer  
Part of my DevOps engineering portfolio: [nexaops-operations-lab / 13-python](https://github.com/vivianokose/nexaops-operations-lab/tree/main/13-python)

* **GitHub:** [github.com/vivianokose](https://github.com/vivianokose)
* **LinkedIn:** [linkedin.com/in/okosechiamaka](https://www.linkedin.com/in/okosechiamaka/)
* **Dev.to:** [dev.to/vivian_okose](https://dev.to/vivian_okose)
* **Hashnode:** [hashnode.com/@vivianokose](https://hashnode.com/@vivianokose)
