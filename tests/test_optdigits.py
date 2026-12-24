import copy,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from examples.optdigits.audit import audit
from meridian.core import parse_plan

class OptDigitsContract(unittest.TestCase):
    def test_graph_separates_training_and_holdout(self):
        plan=json.loads((Path(__file__).resolve().parents[1]/"examples/optdigits/plan.json").read_text())
        with TemporaryDirectory() as td:
            tasks,order=parse_plan(plan,Path(td).resolve())
            for model in ("linear","mlp"):
                self.assertIn("optdigits.tra",tasks[model].inputs)
                self.assertNotIn("optdigits.tes",tasks[model].inputs)
            self.assertEqual(set(tasks["evaluate"].deps),{"linear","mlp"})
            self.assertEqual(tasks["audit"].deps,("evaluate",))
    def test_independent_audit_and_tamper(self):
        labels=[i%10 for i in range(1797)]
        rows=[];cm=[[0]*10 for _ in range(10)]
        for label in labels:cm[label][label]+=1
        for condition in ("clean","occluded"):
            for i,label in enumerate(labels):
                score={"prediction":label,"probabilities":[float(j==label) for j in range(10)]}
                rows.append({"condition":condition,"id":i,"label":label,"linear":score.copy(),"mlp":score.copy()})
        metrics={"accuracy":1.,"nll":0.,"ece_10":0.,"confusion":cm,"per_class_accuracy":[1.]*10}
        report={"conditions":{c:{"linear":copy.deepcopy(metrics),"mlp":copy.deepcopy(metrics),
            "paired":{"candidate_only":0,"baseline_only":0,"both_correct":1797,"both_wrong":0}} for c in ("clean","occluded")}}
        self.assertTrue(audit(rows,report,labels)["verified"])
        report["conditions"]["clean"]["mlp"]["accuracy"]=.9
        with self.assertRaises(ValueError):audit(rows,report,labels)
        report["conditions"]["clean"]["mlp"]["accuracy"]=1.
        rows[0]["mlp"]["prediction"]=9
        with self.assertRaises(ValueError):audit(rows,report,labels)
if __name__=="__main__":unittest.main()
