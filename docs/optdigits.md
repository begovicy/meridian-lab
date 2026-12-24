# Auditable model training and robustness evaluation

Meridian now includes a reproducible, four-stage machine-learning workflow that trains two actual models on the official UCI Optical Recognition of Handwritten Digits dataset, evaluates their probabilities on held-out observations, and independently recomputes the reported statistics.

The dataset contains 3,823 official training samples and 1,797 official test samples from different writers. The experiment preserves this split. Within the training portion, a fixed seeded partition reserves 573 samples for temperature calibration; the remaining 3,250 train the models. The test data are not declared training inputs. The commands are trusted local programs, not sandboxed; the DAG does not enforce OS-level access isolation.

- Baseline: multiclass linear softmax classifier.
- Candidate: 64-unit tanh neural network.
- Both: NumPy implementation, Adam, 40 epochs, identical fixed policy and calibration grid.
- Stress test: the same deterministic 3×3 zeroed block per test example for both models.
- Independent audit: standard-library recomputation of probabilities' validity, labels, accuracy, negative log-likelihood, 10-bin calibration error, confusion matrices, per-class accuracy and paired outcomes.
- Two fresh executions: exact artifact fingerprint comparison and complete declared graph verification.

The dataset bytes are SHA-256 pinned in [policy.json](../examples/optdigits/policy.json). No raw dataset or model weights are committed. The test set includes multiple samples from each writer; we report descriptive comparisons, not independent-example confidence intervals or formal model-release decisions. The simple occlusion test is synthetic, not a measured deployment condition.

## Reproduce

Python 3.11, NumPy 2.4.6, and optionally Pillow 12.2.0 and FFmpeg for media were used for the recorded local experiment.

```sh
python -m venv .venv
# Activate the environment for your OS.
python -m pip install numpy==2.4.6 Pillow==12.2.0
python -m unittest discover -s tests -v
python examples/optdigits/run.py
python examples/optdigits/render.py
```

The runner downloads the official archive only if needed, verifies both dataset digests, creates fresh workspaces under ignored .meridian, fixes numerical thread counts, executes the DAG twice and records verified evidence. Exact byte identity is a local-runtime observation, not a cross-platform promise. The report has no timestamps in model artifacts; the run identifiers and execution records can differ across sessions.

## Recorded experiment

| Condition | Linear accuracy | Neural network accuracy | Linear NLL | Neural network NLL |
| --- | ---: | ---: | ---: | ---: |
| Original test set | 94.10% | 96.27% | 0.183 | 0.172 |
| Occluded test set | 71.56% | 67.72% | 1.234 | 2.392 |

The neural network improves clean accuracy by 2.17 percentage points, but loses 3.84 points against the linear baseline under this occlusion. Calibration error also increases under occlusion for both models. This is why evaluation must include stress conditions and cannot rely on the headline accuracy alone. No claim of state-of-the-art recognition or novel learning algorithms is made.

![Audited numerical experiment](optdigits.png)

[Full evidence and fingerprints](optdigits-evidence.json) | [Animation](optdigits.gif) | [MP4](optdigits.mp4)

## Data attribution and limitations

Alpaydin, E. & Kaynak, C. (1998). Optical Recognition of Handwritten Digits. UCI Machine Learning Repository. [DOI: 10.24432/C50P49](https://doi.org/10.24432/C50P49). [Dataset page and CC BY 4.0 license](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits).

The benchmark uses a small historical dataset, not a frontier language model. It demonstrates actual training, calibration, paired stress evaluation and independently recomputed metrics on observed handwriting samples. It does not prove out-of-distribution robustness, supply-chain security, production readiness or writer-level statistical significance. The data source is external; if its bytes change, the workflow fails rather than silently accepting a different snapshot.
