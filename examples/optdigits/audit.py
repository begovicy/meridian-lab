"""Independently recompute reported metrics from saved predictions (stdlib only)."""
import hashlib,json,math
from pathlib import Path

def audit(records,report,labels):
    if len(labels)!=1797 or len(records)!=2*len(labels):raise ValueError("Wrong record count")
    checks=[]
    for condition in ("clean","occluded"):
        rows=[r for r in records if r["condition"]==condition]
        if [r["id"] for r in rows]!=list(range(len(labels))) or [r["label"] for r in rows]!=labels:
            raise ValueError("Unexpected evaluation identity")
        correct={}
        for model in ("linear","mlp"):
            cm=[[0]*10 for _ in range(10)];loss=[];bins=[[] for _ in range(10)];good=[]
            for r in rows:
                p=r[model]["probabilities"];y=r["label"];pred=r[model]["prediction"]
                if len(p)!=10 or any(not math.isfinite(v) or not 0<=v<=1 for v in p) or abs(sum(p)-1)>1e-12:
                    raise ValueError("Invalid probability vector")
                if pred!=max(range(10),key=lambda j:p[j]):raise ValueError("Prediction mismatch")
                conf=p[pred];hit=int(pred==y)
                cm[y][pred]+=1;good.append(hit);loss.append(-math.log(max(p[y],1e-300)))
                bins[min(9,int(conf*10))].append((hit,conf))
            n=len(rows);correct[model]=good
            actual={"accuracy":sum(good)/n,"nll":math.fsum(loss)/n,
                "ece_10":sum(abs(math.fsum(h-c for h,c in b))/n for b in bins)}
            expected=report["conditions"][condition][model]
            for k,v in actual.items():
                if not math.isclose(v,expected[k],rel_tol=1e-10,abs_tol=1e-12):raise ValueError("Metric mismatch")
            if cm!=expected["confusion"]:raise ValueError("Confusion mismatch")
            for j in range(10):
                if not math.isclose(cm[j][j]/sum(cm[j]),expected["per_class_accuracy"][j],abs_tol=1e-12):
                    raise ValueError("Class metric mismatch")
            checks.append({"condition":condition,"model":model,"rows":n,"verified":True})
        a,b=correct["linear"],correct["mlp"]
        paired={"candidate_only":sum(y and not x for x,y in zip(a,b)),
                "baseline_only":sum(x and not y for x,y in zip(a,b)),
                "both_correct":sum(x and y for x,y in zip(a,b)),
                "both_wrong":sum(not x and not y for x,y in zip(a,b))}
        if paired!=report["conditions"][condition]["paired"]:raise ValueError("Paired outcomes mismatch")
    return {"schema":1,"verified":True,"checks":checks}

if __name__=="__main__":
    raw=Path("optdigits.tes").read_bytes()
    p=json.loads(Path("policy.json").read_text())
    if hashlib.sha256(raw).hexdigest()!=p["dataset"]["test_sha256"]:raise ValueError("Dataset digest mismatch")
    labels=[int(row.split(b",")[-1]) for row in raw.splitlines() if row.strip()]
    result=audit(json.loads(Path("predictions.json").read_text()),json.loads(Path("metrics.json").read_text()),labels)
    with Path("audit.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,allow_nan=False);f.write("\n")
