"""Download the exact official dataset, run two fresh DAG executions, publish evidence.

Run with NumPy installed. Raw data and weights stay in ignored .meridian/.
"""
from pathlib import Path
import hashlib,io,json,os,platform,shutil,sys,urllib.request,zipfile
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from meridian.repeat import repeat_plan
from meridian.core import sha256,verify_run
HERE=Path(__file__).resolve().parent
URL="https://archive.ics.uci.edu/static/public/80/optical+recognition+of+handwritten+digits.zip"
def main():
    # Pin numerical thread count before starting child interpreters.
    for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):os.environ[k]="1"
    seed=ROOT/".meridian/optdigits-source"
    seed.mkdir(parents=True,exist_ok=True)
    policy=json.loads((HERE/"policy.json").read_text())
    if not all((seed/n).is_file() for n in ("optdigits.tra","optdigits.tes")):
        with urllib.request.urlopen(URL,timeout=30) as r:raw=r.read(5_000_001)
        if len(raw)>5_000_000:raise ValueError("Archive too large")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for n in ("optdigits.tra","optdigits.tes"):
                if z.getinfo(n).file_size>1_000_000:raise ValueError("Member too large")
                (seed/n).write_bytes(z.read(n))
    for n,k in [("optdigits.tra","train_sha256"),("optdigits.tes","test_sha256")]:
        if sha256(seed/n)["sha256"]!=policy["dataset"][k]:raise ValueError("Dataset snapshot mismatch")
    for n in ("experiment.py","audit.py","policy.json"):shutil.copyfile(HERE/n,seed/n)
    session,report=repeat_plan(HERE/"plan.json",seed,ROOT/".meridian/sessions",2,2)
    if not report["ok"]:raise RuntimeError("Repeatability failed: "+str(session))
    work=session/"workspace-01";metrics=json.loads((work/"metrics.json").read_text())
    evidence={"schema":1,"source":URL,"runtime":{"python":platform.python_version(),"platform":platform.system(),"machine":platform.machine(),"numpy":metrics["numpy"],"numerical_threads":1},
              "repeatability":report,"metrics":metrics,
              "output_fingerprints":{n:sha256(work/n) for n in ("linear.json","mlp.json","predictions.json","metrics.json","audit.json")},
              "audit":json.loads((work/"audit.json").read_text())}
    (ROOT/"docs/optdigits-evidence.json").write_text(json.dumps(evidence,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"exact_repeatability":report["ok"],"test_count":metrics["test_count"],"conditions":{k:{m:{a:x[a] for a in ("accuracy","nll","ece_10")} for m,x in v.items() if m!="paired"} for k,v in metrics["conditions"].items()}},indent=2))
if __name__=="__main__":main()
