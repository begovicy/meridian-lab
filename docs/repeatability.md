# Local repeatability protocol

A single successful execution does not establish reproducibility. Meridian 0.2 adds an exact repeatability experiment: freeze the plan, snapshot declared external inputs, execute each repetition in a new directory, compare task input/output digests and verify recorded outputs.

Run from the repository root with Python 3.10 or later:

```sh
python -m meridian repeat examples/plan.json --seed examples --repeats 3
```

Each session stores the plan, seed snapshot, separate workspaces, per-run logs and a repeatability.json report. An unsuccessful task or unequal recorded artifact fails the session (exit 1); invalid input or I/O errors return 2. Repetitions use the same machine and interpreter. All declared external inputs, including scripts, must exist in the seed. Generated artifacts must be declared as outputs and connected through dependencies.

This protocol compares bytes, not numerical tolerances or scientific meaning. It cannot prove that undeclared inputs, external services, environment variables, libraries, or hardware were identical. It is not a sandbox: trusted commands may still access or modify files outside their workspace. The seed snapshot is not a cryptographic attestation; a party capable of modifying all data and reports can fabricate a consistent record. Use independent replication, pinned environments and appropriate domain validation before drawing scientific conclusions. No patient, private or proprietary data are used in the bundled synthetic example.
