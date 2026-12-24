import json
import tempfile
import unittest
from pathlib import Path
from meridian.core import run_plan, verify_run

class ContractTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.plan = self.root/"plan.json"
        (self.root/"seed.txt").write_text("seed", encoding="utf-8")

    def pipeline(self):
        tasks = {
            "a":{"argv":["@python","-c","from pathlib import Path; Path('a.txt').write_text(Path('seed.txt').read_text())"],"inputs":["seed.txt"],"outputs":["a.txt"]},
            "b":{"argv":["@python","-c","from pathlib import Path; Path('b.txt').write_text(Path('a.txt').read_text())"],"deps":["a"],"inputs":["a.txt"],"outputs":["b.txt"]}
        }
        self.plan.write_text(json.dumps({"version":1,"tasks":tasks}), encoding="utf-8")
        directory, report = run_plan(self.plan,self.root,self.root/".runs")
        self.assertTrue(report["ok"])
        return directory, report

    def edit_report(self,directory,report):
        (directory/"report.json").write_text(json.dumps(report),encoding="utf-8")

    def test_removed_task_rejected(self):
        directory, report = self.pipeline()
        del report["tasks"]["b"]
        self.edit_report(directory,report)
        with self.assertRaisesRegex(ValueError,"task declaration"): verify_run(directory,self.root)

    def test_removed_output_rejected(self):
        directory, report = self.pipeline()
        report["tasks"]["b"]["outputs"]={}
        self.edit_report(directory,report)
        with self.assertRaisesRegex(ValueError,"artifact declaration"): verify_run(directory,self.root)

    def test_missing_input_record_rejected(self):
        directory, report = self.pipeline()
        report["tasks"]["a"]["inputs"]={}
        self.edit_report(directory,report)
        with self.assertRaisesRegex(ValueError,"artifact declaration"): verify_run(directory,self.root)

    def test_changed_seed_detected(self):
        directory,_ = self.pipeline()
        (self.root/"seed.txt").write_text("changed",encoding="utf-8")
        self.assertFalse(verify_run(directory,self.root)["ok"])

    def test_inconsistent_lineage(self):
        directory,report = self.pipeline()
        report["tasks"]["b"]["inputs"]["a.txt"]["sha256"]="0"*64
        self.edit_report(directory,report)
        result=verify_run(directory,self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any(not row["lineage_match"] for row in result["artifacts"]))

    def test_failed_dependency_cannot_be_successful(self):
        directory,report=self.pipeline()
        report["tasks"]["a"]["status"]="failed"
        report["ok"]=False
        self.edit_report(directory,report)
        with self.assertRaisesRegex(ValueError,"failed dependency"): verify_run(directory,self.root)

    def test_false_success_rejected(self):
        directory,report=self.pipeline()
        report["tasks"]["b"]["exit_code"]=1
        self.edit_report(directory,report)
        with self.assertRaisesRegex(ValueError,"exit code"): verify_run(directory,self.root)

    def test_mutated_input_fails_execution(self):
        self.plan.write_text(json.dumps({"version":1,"tasks":{"a":{"argv":["@python","-c","from pathlib import Path; Path('seed.txt').write_text('mutated')"],"inputs":["seed.txt"]}}}),encoding="utf-8")
        directory,report=run_plan(self.plan,self.root,self.root/".runs")
        self.assertFalse(report["ok"])
        self.assertIn("input changed",report["tasks"]["a"]["error"])
        self.assertFalse(verify_run(directory,self.root)["ok"])

    def test_duplicate_json_key_rejected(self):
        self.plan.write_text('{"version":1,"version":1,"tasks":{}}',encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"duplicate JSON key"):
            run_plan(self.plan,self.root,self.root/".runs")

    def test_complete_graph(self):
        directory,_=self.pipeline()
        result=verify_run(directory,self.root)
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["artifacts"]),4)
        self.assertTrue(all(row["lineage_match"] for row in result["artifacts"]))
