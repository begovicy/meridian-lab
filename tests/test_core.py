import json
from pathlib import Path
import tempfile
import unittest
from meridian.core import parse_plan,run_plan,verify_run

def write_task(path,content,deps=(),inputs=()):
    return {"argv":["@python","-c",f"from pathlib import Path; Path({path!r}).write_text({content!r})"],"outputs":[path],"deps":list(deps),"inputs":list(inputs)}

class MeridianTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.plan=self.root/"plan.json"
    def run_tasks(self,tasks):
        self.plan.write_text(json.dumps({"version":1,"tasks":tasks}))
        return run_plan(self.plan,self.root,self.root/".runs",2)
    def test_pipeline_and_tamper(self):
        d,r=self.run_tasks({"a":write_task("a.txt","a"),"b":write_task("b.txt","b",["a"],["a.txt"])})
        self.assertTrue(r["ok"])
        self.assertTrue(verify_run(d,self.root)["ok"])
        (self.root/"b.txt").write_text("changed")
        self.assertFalse(verify_run(d,self.root)["ok"])
    def test_failure_propagation(self):
        _,r=self.run_tasks({"fail":{"argv":["@python","-c","raise SystemExit(5)"]},"dependent":write_task("never.txt","x",["fail"]),"independent":write_task("yes.txt","ok")})
        self.assertEqual(r["tasks"]["fail"]["exit_code"],5)
        self.assertEqual(r["tasks"]["dependent"]["status"],"blocked")
        self.assertEqual(r["tasks"]["independent"]["status"],"ok")
        self.assertFalse((self.root/"never.txt").exists())
    def test_timeout(self):
        _,r=self.run_tasks({"slow":{"argv":["@python","-c","import time; time.sleep(5)"],"timeout":.1}})
        self.assertEqual(r["tasks"]["slow"]["error"],"timeout")
    def test_missing_output(self):
        _,r=self.run_tasks({"a":{"argv":["@python","-c","pass"],"outputs":["missing.txt"]}})
        self.assertFalse(r["ok"])
    def test_existing_output_protected(self):
        (self.root/"a.txt").write_text("original")
        _,r=self.run_tasks({"a":write_task("a.txt","replacement")})
        self.assertFalse(r["ok"])
        self.assertEqual((self.root/"a.txt").read_text(),"original")
    def test_cycle(self):
        with self.assertRaisesRegex(ValueError,"cycle"):
            parse_plan({"version":1,"tasks":{"a":write_task("a","a",["b"]),"b":write_task("b","b",["a"])}},self.root)
    def test_conflicting_producers(self):
        with self.assertRaisesRegex(ValueError,"multiple producers"):
            self.run_tasks({"a":write_task("a","a"),"b":write_task("a","b")})
    def test_missing_dependency(self):
        with self.assertRaisesRegex(ValueError,"unknown dependency"):
            self.run_tasks({"a":write_task("a","a",["unknown"])})
    def test_implicit_dependency_rejected(self):
        with self.assertRaisesRegex(ValueError,"producer"):
            self.run_tasks({"a":write_task("a","a"),"b":write_task("b","b",inputs=["a"])})
    def test_escape_rejected(self):
        with self.assertRaisesRegex(ValueError,"workspace"):
            self.run_tasks({"a":write_task("../outside","x")})
    def test_plan_tamper(self):
        d,_=self.run_tasks({"a":write_task("a","a")})
        (d/"plan.json").write_text("{}")
        with self.assertRaisesRegex(ValueError,"digest"):
            verify_run(d,self.root)
