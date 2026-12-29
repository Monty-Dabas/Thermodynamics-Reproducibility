import unittest
from fractions import Fraction as F
from scripts.run_retained_response_audit import *

class ResponseAuditTests(unittest.TestCase):
    def test_plucker_bound(self):
        self.assertEqual(plucker_box([1,0,0,0,0,1],[0]*6,0)["status"],"ZERO_EXCLUDED")
        self.assertEqual(plucker_box([1,0,0,0,0,1],[1]*6,1)["status"],"ZERO_COMPATIBLE")
        for k in (1,5):
            x=plucker_box([1,2,3,4,5,6],[1]*6,k)
            self.assertEqual(plucker(x["min_corner"]),x["range"][0])
            self.assertEqual(plucker(x["max_corner"]),x["range"][1])

    def test_orientation_and_endpoint_independence(self):
        args=([0,1,2],[0,0,0],[0,2,0],[F(0)]*3,[F(0)]*3,0)
        x=signed_loop(*args)
        y=signed_loop(args[0],args[2],args[1],args[4],args[3],0)
        self.assertEqual(x["signed_area"],-y["signed_area"])
        self.assertEqual(x["folded_grid_area"],y["folded_grid_area"])
        self.assertEqual(x["return_status"],"CLOSURE_COMPATIBLE")
        self.assertEqual(x["area_status"],"SIGNED_AREA_EXCLUDES_ZERO")
        z=signed_loop([0,1,2],[0,0,0],[1,-1,1],[0]*3,[0]*3,0)
        self.assertEqual(z["signed_area"],0)
        self.assertEqual(z["return_status"],"NONCLOSURE_WITHIN_BOX")
        self.assertGreater(z["folded_grid_area"],0)

    def test_archived_data(self):
        r=run()
        self.assertEqual([x["status"] for x in r["t01d"]],["ZERO_COMPATIBLE"]*2)
        self.assertEqual(len(r["t02"]),8)
        for x in r["t02"]:
            self.assertEqual(x["return_status"],"NONCLOSURE_WITHIN_BOX")
            self.assertLessEqual(x["signed_area_range"][0],x["signed_area"])
            self.assertGreaterEqual(x["signed_area_range"][1],x["signed_area"])
        self.assertEqual(len({(x["spot"],x["band"]) for x in r["t02"]}),4)
