<div align="center">

# MERIDIAN

**One experiment. One execution record. Verifiable artifacts.**

Local-first research orchestration for AI, science and engineering.

![Python](https://img.shields.io/badge/Python-3.10%2B-161B22?logo=python) ![License](https://img.shields.io/badge/License-MIT-161B22) ![Status](https://img.shields.io/badge/Status-research_prototype-161B22)

</div>

Meridian runs explicit directed acyclic graphs (DAGs) of local commands, captures logs and execution results, and records SHA-256 fingerprints of declared inputs and outputs. It is an early, dependency-free prototype for teams exploring reproducible computation.

## Architecture

```mermaid
flowchart LR
    A[Versioned plan] --> B[Validate DAG]
    B --> C[Bounded scheduler]
    C --> D[Independent tasks]
    C --> E[Dependent tasks]
    D --> F[Logs and artifact hashes]
    E --> F
    F --> G[Run report]
    G --> H[Verify outputs]
```

## Quickstart

Python 3.10 or later. No runtime packages are required.

```sh
git clone https://github.com/begovicy/meridian-lab.git
cd meridian-lab
python -m unittest discover -s tests -v
mkdir demo-workspace
python -m meridian run examples/plan.json --workspace demo-workspace --jobs 2
python -m meridian verify .meridian/RUN_ID --workspace demo-workspace
```

Replace RUN_ID with the ID printed by the run command. The example generates seeded synthetic measurements and computes summary statistics. Use a fresh workspace on each run because existing declared outputs are protected.

## Repeatability experiments

Execute the same trusted plan multiple times with declared external inputs copied into fresh workspaces:

```sh
python -m meridian repeat examples/plan.json --seed examples --repeats 3
```

Meridian compares task input/output hashes and verifies the recorded artifacts. A mismatch returns exit 1. See [repeatability protocol](docs/repeatability.md) for the measurement design and limits. This measures exact local repeatability, not independent scientific replication.

A cross-project example connects [ORBITLAB](https://github.com/begovicy/orbitlab) to this workflow: [numerical validation pipeline](docs/physics-workflow.md).

## Verification contract

See [run record verification](docs/verification.md) for the exact integrity checks, failure semantics and limitations introduced in 0.3.0.

## Plan format

```json
{"version":1,"tasks":{"simulate":{"argv":["@python","simulate.py"],"inputs":["simulate.py"],"outputs":["result.json"],"timeout":60},"analyze":{"argv":["@python","analyze.py"],"deps":["simulate"],"inputs":["analyze.py","result.json"],"outputs":["report.json"]}}}
```

Commands execute without a shell; @python resolves to the active Python interpreter. Dependencies are explicit, cycles and conflicting producers are rejected, independent tasks can run concurrently, and descendants of failures are blocked. Each run records its plan, standard output, standard error, task status, timing and file digests. Verify checks the complete declared input/output graph against the current workspace, including producer-consumer consistency. Exit codes: 0 success, 1 failed run or verification, 2 invalid input.

## Scope and security

Only run trusted plans and commands. This is not a sandbox, a signed provenance system, or a distributed scheduler. Commands inherit the local user's privileges and environment; logs and plan files may contain confidential information. The output checks do not constrain what commands can actually write. Timeouts terminate the direct subprocess, not necessarily all descendants. Use isolated workspaces, review logs before sharing, and avoid concurrent external edits. Reproducibility requires pinned dependencies, hardware/OS details and controlled inputs beyond the information captured here.

## Research direction

- Portable execution backends and isolated environments
- Content-addressed artifact storage and resumable runs
- Signed provenance and machine-readable experiment metadata
- Domain adapters for model evaluation, engineering simulation and rendering benchmarks

These are planned capabilities, not implemented features. See [ROADMAP](ROADMAP.md) and [CONTRIBUTING](CONTRIBUTING.md).

MIT licensed. Built under the BEGOVIC open-source initiative.

## Source and security

The source code, tests and MIT license are publicly available in this repository. No separate executable installer is required for the documented source-based workflow. Review [SECURITY.md](SECURITY.md) for the program's access and security limitations. Run the test suite locally before use; independent security review has not been established.

## Example output

[Captured CLI output](assets/cli-output.txt) from the documented example. [Reproduction script](https://github.com/begovicy/begovicy/blob/main/tools/capture_cli.py).
