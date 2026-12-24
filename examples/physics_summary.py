"""Compare two ORBITLAB trajectory captures from the declared workflow."""
import csv
import json
import math
from pathlib import Path


def maximum_position_error(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        values = [float(row["position_error"]) for row in csv.DictReader(stream)]
    if not values or any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("invalid position errors")
    return max(values)


def main():
    coarse = maximum_position_error("coarse.csv")
    fine = maximum_position_error("fine.csv")
    if not 0 < fine < coarse:
        raise ValueError("expected convergence under refinement")
    report = {"model": "normalized planar two-body problem",
              "coarse_steps": 256, "fine_steps": 512,
              "coarse_max_position_error": coarse, "fine_max_position_error": fine,
              "observed_order": math.log2(coarse / fine)}
    with Path("comparison.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
