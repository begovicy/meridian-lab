import tempfile,unittest
from pathlib import Path
from meridian.core import inspect_plan
class InspectTests(unittest.TestCase):
    def test_dependency_layers_and_timeout_chain(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            tasks={"a":{"argv":["@python","-c","raise RuntimeError()"],"timeout":2},
                   "b":{"argv":["@python"],"deps":["a"],"timeout":3},
                   "c":{"argv":["@python"],"timeout":7},
                   "d":{"argv":["@python"],"deps":["b","c"],"timeout":1}}
            r=inspect_plan({"version":1,"tasks":tasks},root)
            self.assertEqual(r["layers"],[["a","c"],["b"],["d"]])
            self.assertEqual(r["critical_timeout_chain"],["c","d"])
            self.assertEqual(r["critical_timeout_seconds"],8)
            self.assertEqual(r["total_timeout_seconds"],13)
            self.assertEqual(list(root.iterdir()),[])
    def test_invalid_graph(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                inspect_plan({"version":1,"tasks":{"a":{"argv":["@python"],"deps":["a"]}}},Path(d))
