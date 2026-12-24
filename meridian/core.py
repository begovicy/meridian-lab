"""Local DAG execution with explicit provenance and bounded concurrency."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
import uuid

NAME = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")

def now():
    return datetime.now(timezone.utc).isoformat()

def sha256(path):
    h=hashlib.sha256()
    size=0
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
            size+=len(chunk)
    return {"sha256":h.hexdigest(),"bytes":size}

def local_path(root, value):
    if not isinstance(value,str) or not value:
        raise ValueError("path must be a nonempty string")
    p=Path(value)
    if p.is_absolute() or p.drive or ".." in p.parts or p == Path("."):
        raise ValueError("paths must stay inside the workspace")
    resolved=(root/p).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("path escapes workspace")
    return resolved

@dataclass(frozen=True)
class Task:
    name: str
    argv: tuple
    deps: tuple
    inputs: tuple
    outputs: tuple
    timeout: float

def parse_plan(data,root):
    if not isinstance(data,dict) or data.get("version")!=1 or not isinstance(data.get("tasks"),dict) or not data["tasks"]:
        raise ValueError("expected version 1 and nonempty tasks object")
    if len(data["tasks"])>256:
        raise ValueError("maximum 256 tasks")
    tasks={}
    output_owner={}
    for name,spec in data["tasks"].items():
        if not isinstance(name,str) or not NAME.fullmatch(name) or not isinstance(spec,dict):
            raise ValueError("invalid task name or definition")
        argv=spec.get("argv")
        if not isinstance(argv,list) or not argv or not all(isinstance(x,str) and "\x00" not in x for x in argv) or not argv[0]:
            raise ValueError(f"{name}: argv must be a nonempty string array")
        def array(key):
            v=spec.get(key,[])
            if not isinstance(v,list) or not all(isinstance(x,str) for x in v) or len(set(v))!=len(v):
                raise ValueError(f"{name}: invalid {key}")
            return tuple(v)
        deps,inputs,outputs=array("deps"),array("inputs"),array("outputs")
        timeout=spec.get("timeout",300)
        if type(timeout) not in (float,int) or not math.isfinite(timeout) or not 0 < timeout <= 86400:
            raise ValueError(f"{name}: invalid timeout")
        ip=tuple(local_path(root,p) for p in inputs)
        op=tuple(local_path(root,p) for p in outputs)
        if len(set(ip))!=len(ip) or len(set(op))!=len(op) or set(ip)&set(op):
            raise ValueError(f"{name}: duplicate or in-place artifacts")
        for path in op:
            if path in output_owner:
                raise ValueError("multiple producers for output")
            output_owner[path]=name
        tasks[name]=Task(name,tuple(argv),deps,inputs,outputs,timeout)
    order=[]
    active=set()
    done=set()
    ancestry={}
    def visit(name):
        if name not in tasks:
            raise ValueError(f"unknown dependency: {name}")
        if name in active:
            raise ValueError("dependency cycle")
        if name in done:
            return ancestry[name]
        active.add(name)
        ancestors=set()
        for dep in tasks[name].deps:
            ancestors.add(dep)
            ancestors.update(visit(dep))
        active.remove(name)
        done.add(name)
        order.append(name)
        ancestry[name]=ancestors
        return ancestors
    for name in tasks:
        visit(name)
    for name,t in tasks.items():
        for p in t.inputs:
            producer=output_owner.get(local_path(root,p))
            if producer and producer not in ancestry[name]:
                raise ValueError(f"{name}: input producer must be a dependency")
    return tasks,order

def fingerprint(root,paths):
    result={}
    for value in paths:
        path=local_path(root,value)
        if not path.is_file():
            raise ValueError(f"missing regular file: {value}")
        result[value]=sha256(path)
    return result

def execute_task(task,root,logs):
    start=time.monotonic()
    report={"name":task.name,"started":now(),"status":"failed"}
    try:
        report["inputs"]=fingerprint(root,task.inputs)
        # Refuse existing outputs: do not overwrite user artifacts or accept stale data.
        for item in task.outputs:
            if local_path(root,item).exists():
                raise ValueError(f"output already exists: {item}")
        argv=list(task.argv)
        if argv[0]=="@python":
            argv[0]=sys.executable
        with (logs/(task.name+".stdout")).open("wb") as out,(logs/(task.name+".stderr")).open("wb") as err:
            proc=subprocess.run(argv,cwd=root,stdout=out,stderr=err,timeout=task.timeout,check=False,shell=False)
        report["exit_code"]=proc.returncode
        if proc.returncode != 0:
            raise ValueError("nonzero exit status")
        report["outputs"]=fingerprint(root,task.outputs)
        report["status"]="ok"
    except subprocess.TimeoutExpired:
        report["error"]="timeout"
    except (OSError,ValueError) as exc:
        report["error"]=str(exc)
    report["finished"]=now()
    report["duration_seconds"]=round(time.monotonic()-start,6)
    return report

def run_plan(plan_path,root,run_base,jobs=2):
    root=Path(root).resolve(strict=True)
    if not root.is_dir() or type(jobs)!=int or not 1<=jobs<=16:
        raise ValueError("workspace must be a directory; jobs must be 1–16")
    raw=Path(plan_path).read_bytes()
    tasks,order=parse_plan(json.loads(raw),root)
    base=Path(run_base).resolve()
    # Keep execution metadata separate from declared artifacts.
    for task in tasks.values():
        for value in task.inputs+task.outputs:
            p=local_path(root,value)
            if p==base or p.is_relative_to(base):
                raise ValueError("artifact cannot be inside run metadata directory")
    run_id=uuid.uuid4().hex
    run_dir=base/run_id
    logs=run_dir/"logs"
    logs.mkdir(parents=True,exist_ok=False)
    (run_dir/"plan.json").write_bytes(raw)
    report={"schema":1,"run_id":run_id,"plan_sha256":hashlib.sha256(raw).hexdigest(),
            "started":now(),"python":sys.version.split()[0],"platform":sys.platform,
            "tasks":{}}
    pending=set(order)
    running={}
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        while pending or running:
            for name in order:
                if name not in pending:
                    continue
                deps=tasks[name].deps
                if not all(d in report["tasks"] for d in deps):
                    continue
                if any(report["tasks"][d]["status"]!="ok" for d in deps):
                    report["tasks"][name]={"name":name,"status":"blocked","error":"dependency failed"}
                    pending.remove(name)
                elif len(running)<jobs:
                    running[executor.submit(execute_task,tasks[name],root,logs)]=name
                    pending.remove(name)
            if running:
                finished,_=wait(running,return_when=FIRST_COMPLETED)
                for future in finished:
                    name=running.pop(future)
                    report["tasks"][name]=future.result()
            elif pending:
                raise RuntimeError("scheduler made no progress")
    report["finished"]=now()
    report["ok"]=all(t["status"]=="ok" for t in report["tasks"].values())
    (run_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return run_dir,report

def verify_run(run_dir,root):
    root=Path(root).resolve(strict=True)
    run_dir=Path(run_dir)
    report=json.loads((run_dir/"report.json").read_text(encoding="utf-8"))
    raw=(run_dir/"plan.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=report["plan_sha256"]:
        raise ValueError("plan digest mismatch")
    results=[]
    for name,task in sorted(report["tasks"].items()):
        if task["status"]!="ok":
            continue
        for value,expected in task["outputs"].items():
            path=local_path(root,value)
            match=path.is_file() and sha256(path)==expected
            results.append({"task":name,"path":value,"match":match})
    return {"ok":bool(report["ok"]) and all(x["match"] for x in results),"artifacts":results}
