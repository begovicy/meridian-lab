"""Train and evaluate small NumPy classifiers on the official UCI split.

No network, no test data in training, no pickle. JSON artifacts are deterministic
on the recorded runtime. All hyperparameters are specified in policy.json.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

def save(path,value):
    with Path(path).open("x",encoding="utf-8",newline="\n") as f:
        json.dump(value,f,sort_keys=True,separators=(",",":"),allow_nan=False)
        f.write("\n")

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def load_data(path,n,digest):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("Dataset digest mismatch")
    a=np.loadtxt(path,delimiter=",",dtype=np.int64)
    if a.shape!=(n,65) or np.any((a[:,:64]<0)|(a[:,:64]>16)) or np.any((a[:,64]<0)|(a[:,64]>9)):
        raise ValueError("Unexpected dataset shape or range")
    return a[:,:64].astype(float)/16,a[:,64]

def softmax(logits):
    z=logits-logits.max(axis=1,keepdims=True)
    e=np.exp(z)
    return e/e.sum(axis=1,keepdims=True)

def nll(probs,y):
    return float(-np.log(np.maximum(probs[np.arange(len(y)),y],1e-300)).mean())

def forward(X,params):
    if len(params)==2:return X@params[0]+params[1]
    return np.tanh(X@params[0]+params[1])@params[2]+params[3]

def fit(X,y,kind,seed,epochs,lr):
    rng=np.random.default_rng(seed)
    if kind=="linear":
        params=[rng.normal(0,.05,(64,10)),np.zeros(10)]
    elif kind=="mlp":
        params=[rng.normal(0,1/8,(64,64)),np.zeros(64),rng.normal(0,1/8,(64,10)),np.zeros(10)]
    else:raise ValueError("Unknown model")
    m=[np.zeros_like(p) for p in params];v=[p.copy() for p in m];step=0
    for _ in range(epochs):
        order=rng.permutation(len(X))
        for i in range(0,len(X),128):
            ids=order[i:i+128];x=X[ids];labels=y[ids]
            if kind=="linear":
                d=softmax(forward(x,params));d[np.arange(len(x)),labels]-=1;d/=len(x)
                grads=[x.T@d,d.sum(axis=0)]
            else:
                h=np.tanh(x@params[0]+params[1]);d=softmax(h@params[2]+params[3])
                d[np.arange(len(x)),labels]-=1;d/=len(x)
                dh=(d@params[2].T)*(1-h*h)
                grads=[x.T@dh,dh.sum(axis=0),h.T@d,d.sum(axis=0)]
            step+=1
            for j,g in enumerate(grads):
                if j%2==0:g=g+1e-4*params[j]
                m[j]=.9*m[j]+.1*g;v[j]=.999*v[j]+.001*g*g
                params[j]-=lr*(m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.999**step))+1e-8)
    if not all(np.isfinite(p).all() for p in params):raise ValueError("Nonfinite weights")
    return params

def train(kind):
    p=read("policy.json")
    X,y=load_data("optdigits.tra",3823,p["dataset"]["train_sha256"])
    # Fixed validation partition drawn only from official training data.
    rng=np.random.default_rng(p["split_seed"]);order=rng.permutation(len(X))
    val=order[:573];train=order[573:]
    params=fit(X[train],y[train],kind,p["model_seed"],p["epochs"],p["learning_rate"])
    logits=forward(X[val],params)
    candidates=[.5,.65,.8,1.,1.2,1.5,2.,3.]
    temperature=min(candidates,key=lambda t:nll(softmax(logits/t),y[val]))
    save(kind+".json",{"kind":kind,"numpy":np.__version__,"training_count":len(train),
         "validation_count":len(val),"temperature":temperature,
         "validation_nll":nll(softmax(logits/temperature),y[val]),
         "params":[a.tolist() for a in params]})

def metrics(p,y):
    pred=p.argmax(axis=1);conf=p.max(axis=1);correct=pred==y
    cm=np.zeros((10,10),dtype=int);np.add.at(cm,(y,pred),1)
    bins=np.minimum(9,(conf*10).astype(int))
    ece=sum(float((bins==i).mean())*abs(float(correct[bins==i].mean())-float(conf[bins==i].mean()))
            for i in range(10) if np.any(bins==i))
    return {"accuracy":float(correct.mean()),"nll":nll(p,y),"ece_10":ece,
            "confusion":cm.tolist(),"per_class_accuracy":(cm.diagonal()/cm.sum(axis=1)).tolist()}

def occlude(X,seed):
    rng=np.random.default_rng(seed);out=X.copy().reshape(-1,8,8)
    for i in range(len(out)):
        r,c=rng.integers(0,6,size=2)
        out[i,r:r+3,c:c+3]=0
    return out.reshape(-1,64)

def evaluate():
    policy=read("policy.json")
    X,y=load_data("optdigits.tes",1797,policy["dataset"]["test_sha256"])
    models={k:read(k+".json") for k in ("linear","mlp")}
    scores={};records=[]
    for condition,xx in [("clean",X),("occluded",occlude(X,policy["occlusion_seed"]))]:
        probs={}
        for k,model in models.items():
            params=[np.array(a) for a in model["params"]]
            probs[k]=softmax(forward(xx,params)/model["temperature"])
        scores[condition]={k:metrics(p,y) for k,p in probs.items()}
        for i,label in enumerate(y):
            records.append({"condition":condition,"id":i,"label":int(label),
                **{k:{"prediction":int(p[i].argmax()),"probabilities":p[i].tolist()} for k,p in probs.items()}})
        a=probs["linear"].argmax(axis=1)==y;b=probs["mlp"].argmax(axis=1)==y
        scores[condition]["paired"]={"candidate_only":int((b&~a).sum()),"baseline_only":int((a&~b).sum()),
            "both_correct":int((a&b).sum()),"both_wrong":int((~a&~b).sum())}
    save("predictions.json",records)
    save("metrics.json",{"schema":1,"policy":policy,"numpy":np.__version__,"test_count":len(y),
        "models":{k:{key:v for key,v in m.items() if key!="params"} for k,m in models.items()},"conditions":scores})

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=["linear","mlp","evaluate"])
    a=p.parse_args()
    if a.stage=="evaluate":evaluate()
    else:train(a.stage)
