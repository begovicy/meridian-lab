# Run record verification

A run report is checked against the original plan. Verification rejects missing or unexpected task records, missing or unexpected declared artifacts, malformed digests, success with nonzero exit status, inconsistent dependency outcomes and duplicate JSON keys.

For each successful task, verification checks both declared inputs and outputs against the current workspace. For generated inputs, the producer and consumer fingerprints must agree. During execution, the runner checks input fingerprints again after a successful command; changed declared inputs cause failure. The final report is published atomically from a temporary file.

A verification failure distinguishes inconsistent records (exit 2) from changed artifacts or unsuccessful execution (exit 1). Successful verification returns exit 0.

This is integrity checking against an unsigned local record, not cryptographic attestation. It cannot detect an adversary who can replace the plan, report and artifacts consistently. Commands are trusted, not isolated. Concurrent writes and transient modifications can evade before/after hashing. Atomic publication does not guarantee recovery from power loss. Retain original inputs and generated files for verification; deletion of intermediate artifacts now fails verification.

Regression tests exercise omitted records, changed inputs, inconsistent lineage, invalid status and duplicate keys. Existing schema-1 reports with complete declarations remain readable.
