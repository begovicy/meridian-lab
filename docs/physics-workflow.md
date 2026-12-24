# Cross-project numerical validation workflow

This example integrates Meridian with ORBITLAB v0.2.0. Two RK4 integrations of the normalized planar two-body problem run independently; a dependent task calculates their maximum trajectory position errors and observed convergence order. Meridian repeats the complete workflow and checks byte equality of all declared artifacts.

From the Meridian repository root (PowerShell):

```powershell
git clone --branch v0.2.0 --depth 1 https://github.com/begovicy/orbitlab.git .meridian/orbitlab-source
New-Item -ItemType Directory -Force .meridian/physics-seed
Copy-Item .meridian/orbitlab-source/orbitlab.py .meridian/physics-seed/
Copy-Item examples/physics_summary.py .meridian/physics-seed/
python -m meridian repeat examples/physics-plan.json --seed .meridian/physics-seed --repeats 3
```

Use the printed session directory to inspect the seed manifest, per-run reports, logs and comparison.json in each workspace. The input source is pinned to a release tag for convenience; the run records the actual copied source digest. Inspect both repositories before execution.

This demonstrates coordination and deterministic local execution of a known analytical problem. It is not a new physical discovery, real spacecraft navigation, or replication on independent hardware. Floating-point outputs can differ between platforms. Exact matching on one machine does not establish scientific validity.
