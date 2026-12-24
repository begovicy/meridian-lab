import json
import tempfile
import unittest
from pathlib import Path
from meridian.repeat import repeat_plan

class RepeatTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.seed=self.root/"seed"
        self.seed.mkdir()
        self.plan=self.root/"plan.json"
        self.base=self.root/"sessions"
    def run_tasks(self,tasks,**kwargs):
        self.plan.write_text(json.dumps({"version":1,"tasks":tasks}),encoding="utf-8")
        return repeat_plan(self.plan,self.seed,self.base,**kwargs)
    def test_deterministic(self):
        (self.seed/"data.txt").write_text("hello",encoding="utf-8")
        (self.seed/"undeclared.txt").write_text("do not copy",encoding="utf-8")
        tasks={"transform":{"argv":["@python","-c","from pathlib import Path; Path('result.txt').write_text(Path('data.txt').read_text().upper())"],"inputs":["data.txt"],"outputs":["result.txt"]}}
        session,r=self.run_tasks(tasks,repeats=3)
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["comparisons"]),2)
        self.assertEqual(len(r["seed"]),1)
        self.assertFalse((session/"workspace-01"/"undeclared.txt").exists())
        self.assertEqual((session/"workspace-03"/"result.txt").read_text(),"HELLO")
    def test_changed_output_detected(self):
        tasks={"a":{"argv":["@python","-c","from pathlib import Path; Path('x').write_text(Path.cwd().name)"],"outputs":["x"]}}
        _,r=self.run_tasks(tasks)
        self.assertFalse(r["ok"])
        self.assertEqual(r["comparisons"][0]["differences"][0]["kind"],"outputs")
    def test_failed_repetition(self):
        _,r=self.run_tasks({"a":{"argv":["@python","-c","raise SystemExit(3)"]}})
        self.assertFalse(r["ok"])
        self.assertTrue(r["comparisons"][0]["equal"])
    def test_missing_input(self):
        with self.assertRaisesRegex(ValueError,"missing regular input"):
            self.run_tasks({"a":{"argv":["@python","-c","pass"],"inputs":["missing.txt"]}})
    def test_produced_input_not_seeded(self):
        tasks={"a":{"argv":["@python","-c","from pathlib import Path; Path('x').write_text('A')"],"outputs":["x"]},
               "b":{"argv":["@python","-c","from pathlib import Path; Path('y').write_text(Path('x').read_text()+'B')"],"deps":["a"],"inputs":["x"],"outputs":["y"]}}
        session,r=self.run_tasks(tasks)
        self.assertTrue(r["ok"])
        self.assertEqual(r["seed"],[])
        self.assertEqual((session/"workspace-02"/"y").read_text(),"AB")
    def test_limits(self):
        for args in ({"repeats":1},{"repeats":6},{"jobs":0}):
            with self.assertRaises(ValueError): self.run_tasks({"a":{"argv":["@python","-c","pass"]}},**args)
    def test_seed_unchanged(self):
        (self.seed/"x").write_text("original")
        _,r=self.run_tasks({"a":{"argv":["@python","-c","from pathlib import Path; Path('x').write_text('mutated')"],"inputs":["x"]}})
        self.assertEqual((self.seed/"x").read_text(),"original")
        self.assertTrue(r["seed_and_plan_intact"])
