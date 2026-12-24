"""Controlled local repetitions with exact artifact comparison."""
import hashlib
import json
from pathlib import Path
import shutil
import uuid

from .core import decode, local_path, parse_plan, run_plan, sha256, verify_run


def copy_file(source, destination):
    if not source.is_file():
        raise ValueError(f"missing regular input: {source.name}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as src, destination.open("xb") as dst:
        shutil.copyfileobj(src, dst, 1024 * 1024)


def differences(reference, candidate):
    result = []
    for name in sorted(set(reference) | set(candidate)):
        a, b = reference.get(name, {}), candidate.get(name, {})
        if a.get("status") != b.get("status"):
            result.append({"task": name, "kind": "status",
                           "reference": a.get("status"), "candidate": b.get("status")})
        for kind in ("inputs", "outputs"):
            left, right = a.get(kind, {}), b.get(kind, {})
            for path in sorted(set(left) | set(right)):
                if left.get(path) != right.get(path):
                    result.append({"task": name, "kind": kind, "path": path,
                                   "reference": left.get(path), "candidate": right.get(path)})
    return result


def repeat_plan(plan_path, seed_root, session_base, repeats=2, jobs=2):
    """Execute trusted plans in fresh directories seeded with declared inputs."""
    if type(repeats) is not int or not 2 <= repeats <= 5:
        raise ValueError("repeats must be 2-5")
    if type(jobs) is not int or not 1 <= jobs <= 16:
        raise ValueError("jobs must be 1-16")
    seed_root = Path(seed_root).resolve(strict=True)
    if not seed_root.is_dir():
        raise ValueError("seed must be a directory")
    raw = Path(plan_path).read_bytes()
    session = Path(session_base).resolve() / uuid.uuid4().hex
    session.mkdir(parents=True, exist_ok=False)
    snapshot = session / "seed"
    snapshot.mkdir()
    layout = session / "layout"
    layout.mkdir()
    tasks, _ = parse_plan(decode(raw), layout)
    produced = {local_path(layout, p) for t in tasks.values() for p in t.outputs}
    copied = {}
    for task in tasks.values():
        for label in task.inputs:
            target = local_path(layout, label)
            if target in produced or target in copied:
                continue
            relative = target.relative_to(layout).as_posix()
            source = local_path(seed_root, relative)
            destination = local_path(snapshot, relative)
            before = sha256(source) if source.is_file() else None
            copy_file(source, destination)
            digest = sha256(destination)
            if before != digest or sha256(source) != digest:
                raise ValueError(f"seed changed during snapshot: {relative}")
            copied[target] = {"path": relative, **digest}
    manifest = sorted(copied.values(), key=lambda x: x["path"])
    frozen = session / "plan.json"
    frozen.write_bytes(raw)
    reports, records = [], []
    def seed_intact():
        return all(sha256(local_path(snapshot, e["path"])) ==
                   {k:e[k] for k in ("sha256","bytes")} for e in manifest)
    for i in range(1, repeats+1):
        workspace = session / f"workspace-{i:02d}"
        workspace.mkdir()
        if not seed_intact() or frozen.read_bytes() != raw:
            raise ValueError("session seed or plan changed")
        for entry in manifest:
            source = local_path(snapshot, entry["path"])
            target = local_path(workspace, entry["path"])
            copy_file(source, target)
            if sha256(target) != {k:entry[k] for k in ("sha256","bytes")}:
                raise ValueError("seed copy digest mismatch")
        run_dir, report = run_plan(frozen, workspace, session / "runs", jobs)
        verification = verify_run(run_dir, workspace)
        records.append({"index":i,"run_dir":run_dir.relative_to(session).as_posix(),
                        "workspace":workspace.name,"ok":report["ok"] and verification["ok"]})
        reports.append(report)
    comparisons = []
    for index, report in enumerate(reports[1:], 2):
        diff = differences(reports[0]["tasks"], report["tasks"])
        comparisons.append({"reference":1,"candidate":index,"equal":not diff,"differences":diff})
    for record in records:
        check = verify_run(session / record["run_dir"], session / record["workspace"])
        record["final_verification"] = check
        record["ok"] = record["ok"] and check["ok"]
    intact = seed_intact() and frozen.read_bytes() == raw
    result = {"schema":1,"kind":"exact-repeatability","session_id":session.name,
              "plan_sha256":hashlib.sha256(raw).hexdigest(),"seed":manifest,
              "repeats":records,"comparisons":comparisons,"seed_and_plan_intact":intact,
              "ok":intact and all(r["ok"] for r in records) and all(c["equal"] for c in comparisons)}
    with (session/"repeatability.json").open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(result,stream,sort_keys=True,indent=2)
        stream.write("\n")
    return session,result
