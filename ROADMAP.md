# Research roadmap

## 0.1 — local execution foundation (implemented)
Explicit DAG, bounded thread scheduler, timeout, per-task logs, artifact SHA-256, failure propagation and verification.

## 0.2 — artifact and repeatability layer (partial implementation)
Implemented exact repeatability reports and declared-input snapshots. Proposed: content-addressed storage, atomic manifests, dependency/environment capture and broader corruption detection. Measure recovery under injected failures and compare output stability across operating systems.

## 0.3 — isolated execution (proposed)
Container-backed workers, resource limits, explicit environment allowlists and task cancellation. Require threat modeling before accepting any untrusted workload.

## 0.4 — domain integrations (proposed)
AI evaluation pipelines, simulation sweeps, rendering benchmarks and data-quality workflows. Begin with small open synthetic fixtures; publish methodology, baselines and limitations.

## 1.0 — interoperability (proposed)
Documented artifact schemas, signed provenance, independently reproducible benchmarks, stable APIs and external review. No claim of safety-critical readiness without domain-specific validation.

Prioritize correctness, independently reproducible evidence and external feedback over repository count.
