"""Isolated tests: installed SDK only; no default CI dependency."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import random
import unittest

from experiments.raman_sdk.run import analyze,archive,decode,sdk_pin,exact,make_record

EXAMPLE=Path(__file__).with_name("cycle.example.json")


class Checks(unittest.TestCase):
    def test_sdk_pin_and_archive(self):
        self.assertIsInstance(sdk_pin(),str)
        results=archive()
        self.assertEqual(len(results),8)
        self.assertTrue(all(x["legacy_exact_match"] for x in results))
        self.assertEqual(sum(x["return_status"]=="NONCLOSURE_WITHIN_BOX" for x in results),8)
        five=[x for x in results if x["k"]==5]
        self.assertEqual(sum(x["area_status"]=="SIGNED_AREA_EXCLUDES_ZERO" for x in five),2)
        self.assertTrue(all(x["physical_reversibility"]=="NOT_ESTABLISHED_BY_THIS_READOUT" for x in results))

    def test_template_and_orientation(self):
        record=decode(EXAMPLE.read_bytes())
        a=analyze(record,1)
        self.assertEqual(a["signed_area"],F(275,2))
        self.assertEqual(a["return_status"],"CLOSURE_COMPATIBLE")
        self.assertEqual(a["area_status"],"SIGNED_AREA_EXCLUDES_ZERO")
        swapped={**record,"heating":record["cooling"],"cooling":record["heating"]}
        b=analyze(swapped,1)
        self.assertEqual(a["signed_area"],-b["signed_area"])
        self.assertEqual(a["signed_area_range"],tuple(-x for x in reversed(b["signed_area_range"])))
        self.assertEqual(a["folded_grid_area"],b["folded_grid_area"])
        self.assertEqual(a["return_gap"],-b["return_gap"])

    def test_fresh_exact_corners(self):
        rng=random.Random(1625)
        for trial in range(24):
            t=[300,330+rng.randrange(30),425,500]
            readings=[F(rng.randrange(-30,30),7) for _ in range(8)]
            errs=[F(rng.randrange(5),13) for _ in range(8)]
            k=F(trial%3)
            h=[{"center":x,"center_err":e} for x,e in zip(readings[:4],errs[:4])]
            c=[{"center":x,"center_err":e} for x,e in zip(readings[4:],errs[4:])]
            out=analyze(make_record("trial-"+str(trial),t,h,c),k)
            def direct(x):
                d=[x[i+4]-x[i] for i in range(4)]
                return sum(F(t[i+1]-t[i],2)*(d[i]+d[i+1]) for i in range(3))
            oracle=[direct(x) for x in product(*[(x-k*e,x+k*e) for x,e in zip(readings,errs)])]
            self.assertEqual(out["signed_area"],direct(readings))
            self.assertEqual(out["signed_area_range"],(min(oracle),max(oracle)))

    def test_refusals(self):
        initial=decode(EXAMPLE.read_bytes())
        for key,value in [("response_unit","Hz"),("temperature_unit","C"),
                          ("temperatures_K",[300,300,425,500]),("heating",[]),
                          ("cooling",[{}]*4),("record_id","")]:
            record={**initial,key:value}
            with self.assertRaises((ValueError,KeyError,TypeError)):
                analyze(record,1)
        for bad in (-1,"-1/3"):
            with self.assertRaises(ValueError): analyze(initial,bad)
        record=deepcopy(initial); record["heating"][0]["error"]="-1"
        with self.assertRaises(ValueError): analyze(record,1)
        with self.assertRaises(ValueError): exact(1.0)
        with self.assertRaises(ValueError): exact(True)
        with self.assertRaises(ValueError): decode(b'{"x":1,"x":2}')
        with self.assertRaises(ValueError): decode(b'{"x":NaN}')


if __name__=="__main__":
    unittest.main()
