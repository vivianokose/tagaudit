# tagaudit

A small command-line tool that finds AWS EC2 instances missing required tags.

Untagged resources are how cloud bills get out of hand. Nobody knows who owns them, which project pays for them, or whether they can be deleted. `tagaudit` lists every live instance in a region that is missing a required tag, and exits with code 1 when it finds one, so it can fail a pipeline.

```text
$ tagaudit ec2 --region us-east-1
                  EC2 tag audit: us-east-1
┏━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┓
┃ Instance ID         ┃ Name             ┃ Missing tags ┃
┡━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━┩
│ i-0abc123def4567890 │ tagaudit-target  │ Owner        │
└─────────────────────┴──────────────────┴──────────────┘
```

## Install and run

Needs Python 3.12+, [uv](https://docs.astral.sh/uv/), and AWS credentials (the same ones the AWS CLI uses).

```bash
git clone https://github.com/vivianokose/tagaudit.git
cd tagaudit
uv sync
uv run tagaudit ec2 --region us-east-1
```

Choose your own required tags (repeat `-r`):

```bash
uv run tagaudit ec2 -r Project -r Owner -r CostCenter
```

| Exit code | Meaning |
|---|---|
| 0 | Every instance has the required tags (or there are none) |
| 1 | At least one instance is missing a tag |
| 2 | The AWS call failed (credentials, permissions, region) |

The tool only reads. It needs `ec2:DescribeInstances` and nothing else.

## How it's built

| Piece | Tool | Why |
|---|---|---|
| Project and dependencies | `uv`, `pyproject.toml`, `uv.lock` | One file describes the project; the lock file pins exact versions |
| CLI | `typer` + `rich` | Options, `--help` and a readable table for free |
| AWS | `boto3` with a paginator | Handles accounts with more instances than fit in one response |
| Lint and format | `ruff` | One fast tool instead of three |
| Types | `mypy --strict` + `boto3-stubs` | Catches wrong field names before the code runs |
| Tests | `pytest` + `unittest.mock` | Fake AWS responses, so tests need no account and cost nothing |
| CI | GitHub Actions | Lint, types and tests on every push and pull request |

Layout:

```text
src/tagaudit/
  audit.py   # talks to AWS and decides what is missing
  cli.py     # the command line: options, table, exit codes
tests/
  test_audit.py
```

The audit logic is kept separate from the CLI so it can be tested on its own.

## Develop

```bash
uv run ruff check .
uv run ruff format .
uv run mypy src
uv run pytest
```

## Things the original lab got wrong (and how they're fixed here)

- It used a list as a default argument (`required=["Project", ...]`), a classic Python trap where the list is shared between calls. Fixed with `None` and a constant.
- It printed "No tag violations" only when there were **no instances at all**, and counted compliant instances as problems. Fixed: violations are filtered first, and each case gets its own message.
- It never installed `boto3`, and `mypy --strict` fails without its type stubs. Both are in `pyproject.toml`.
- It reported terminated instances, which stay visible for about an hour after they're gone. Now filtered out.

Part of my DevOps portfolio: [nexaops-operations-lab / 13-python](https://github.com/vivianokose/nexaops-operations-lab/tree/main/13-python).
