# Changelog

## 0.3.0
- Verify complete task and artifact declarations against the recorded plan.
- Verify declared inputs, outputs and producer-consumer fingerprints.
- Reject inconsistent outcomes, duplicate JSON keys and malformed hashes.
- Detect input changes during execution and atomically publish the run report.
- Ten regression tests for the verification contract.


## 0.2.0
- Controlled repetitions with declared-input snapshots and fresh workspaces.
- Exact digest comparisons for task inputs and outputs.
- Session-level report, per-run output verification and failure exit codes.
- Seven repeatability tests and a documented measurement protocol.

## 0.1.0
Initial local DAG execution and artifact verification.
