# Security policy

## Scope and status

This is open-source research/developer software, distributed under the MIT license, with no claim of independent security certification. Review the source and test it in an appropriate environment before use.

Executes commands specified in a trusted local plan with the current user's permissions. Child processes may access files, secrets or the network. This is NOT a sandbox. Inspect every plan and use an isolated environment for experiments. Logs and manifests may contain confidential information.

## Report a vulnerability

Use the repository's Security tab / Report a vulnerability if private reporting is available. Do not post secrets, exploit details, or personal data publicly. If private reporting is unavailable, open an issue requesting a confidential reporting channel without disclosing the vulnerability.

Include the affected version or commit, a minimal reproduction, impact, and suggested mitigation if known. Do not test against systems without permission.

## Verification

Review the commit history and source before execution. Run the documented test suite from a clean checkout:

```sh
python -m unittest discover -s tests -v
```

Passing tests and public source code are not guarantees that software is vulnerability-free.
