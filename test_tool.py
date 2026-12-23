import unittest
from decimal import Decimal
from tool import analyze


class Tests(unittest.TestCase):
    def p(self):
        return {"snapshots":[{"symbol":"X","timestamp":"2026-01-01T10:00:00Z","bids":[[99,4],[98,2]],"asks":[[101,3],[102,1]]}]}
    def test_valid(self):
        r=analyze(self.p())["snapshots"][0];self.assertTrue(r["usable"]);self.assertEqual(r["spread"],Decimal(2));self.assertEqual(r["depth_imbalance"],Decimal(".2"))
    def test_crossed(self):
        p=self.p();p["snapshots"][0]["asks"][0][0]=98
        self.assertIn("CROSSED_BOOK",analyze(p)["snapshots"][0]["issues"])
    def test_locked(self):
        p=self.p();p["snapshots"][0]["asks"][0][0]=99
        self.assertIn("LOCKED_BOOK",analyze(p)["snapshots"][0]["issues"])
    def test_unsorted(self):
        p=self.p();p["snapshots"][0]["bids"].reverse()
        self.assertIn("UNSORTED_BIDS",analyze(p)["snapshots"][0]["issues"])
    def test_duplicates(self):
        p=self.p();p["snapshots"][0]["bids"].append([98,1])
        self.assertIn("DUPLICATE_BIDS_LEVEL",analyze(p)["snapshots"][0]["issues"])
    def test_empty(self):
        p=self.p();p["snapshots"][0]["asks"]=[]
        self.assertIn("EMPTY_ASKS",analyze(p)["snapshots"][0]["issues"])
    def test_bad_size(self):
        p=self.p();p["snapshots"][0]["bids"][0][1]=-1
        with self.assertRaises(ValueError):analyze(p)
    def test_duplicate_snapshot(self):
        p=self.p();p["snapshots"]*=2
        self.assertIn("DUPLICATE_SNAPSHOT",analyze(p)["snapshots"][1]["issues"])
