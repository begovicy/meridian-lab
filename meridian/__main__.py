import argparse
import json
import sys
from pathlib import Path
from .core import run_plan, verify_run, inspect_plan, decode
from .repeat import repeat_plan

def main(argv=None):
    parser=argparse.ArgumentParser(description="Meridian local experiment orchestration")
    sub=parser.add_subparsers(dest="cmd",required=True)
    run=sub.add_parser("run")
    run.add_argument("plan",type=Path)
    run.add_argument("--workspace",type=Path,default=Path("."))
    run.add_argument("--runs",type=Path,default=Path(".meridian"))
    run.add_argument("--jobs",type=int,default=2)
    repeat=sub.add_parser("repeat")
    repeat.add_argument("plan",type=Path)
    repeat.add_argument("--seed",type=Path,default=Path("."))
    repeat.add_argument("--sessions",type=Path,default=Path(".meridian/sessions"))
    repeat.add_argument("--repeats",type=int,default=2)
    repeat.add_argument("--jobs",type=int,default=2)
    inspect=sub.add_parser("inspect",help="validate and preview dependencies without execution")
    inspect.add_argument("plan",type=Path)
    inspect.add_argument("--workspace",type=Path,default=Path("."))
    verify=sub.add_parser("verify")
    verify.add_argument("run_dir",type=Path)
    verify.add_argument("--workspace",type=Path,default=Path("."))
    try:
        args=parser.parse_args(argv)
        if args.cmd=="inspect":
            print(json.dumps(inspect_plan(decode(args.plan.read_bytes()),args.workspace),indent=2,allow_nan=False))
            return 0
        if args.cmd=="run":
            path,report=run_plan(args.plan,args.workspace,args.runs,args.jobs)
            print(json.dumps({"run_dir":str(path),"ok":report["ok"],"tasks":{n:t["status"] for n,t in report["tasks"].items()}},indent=2))
            return 0 if report["ok"] else 1
        if args.cmd=="repeat":
            path,result=repeat_plan(args.plan,args.seed,args.sessions,args.repeats,args.jobs)
            print(json.dumps({"session_dir":str(path),"ok":result["ok"],"repeats":len(result["repeats"]),"comparisons":result["comparisons"]},indent=2))
            return 0 if result["ok"] else 1
        result=verify_run(args.run_dir,args.workspace)
        print(json.dumps(result,indent=2))
        return 0 if result["ok"] else 1
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(f"meridian: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
