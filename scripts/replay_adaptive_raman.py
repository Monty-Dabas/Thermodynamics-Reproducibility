"""Conditional exact minimum follow-up for archived signed Raman loop area."""
from fractions import Fraction as F
from itertools import combinations, product
import json
import unittest
from run_retained_response_audit import load, selected_fits, signed_loop, encode

PIN="278adbe87a3a1c736ac44349146191c17ab5b514370111c55ecfc4ece7b7ed4b"


def plan(center, radii):
    if any(r < 0 for r in radii):
        raise ValueError("negative contribution radius")
    remaining=sum(radii)
    if center==0:
        return None
    chosen=[]
    for i in sorted(range(len(radii)),key=lambda i:(-radii[i],i)):
        if remaining < abs(center):
            break
        chosen.append(i)
        remaining-=radii[i]
    return {"selected":chosen,"remaining_radius":remaining,
            "range":[center-remaining,center+remaining]}


def reference(center,radii):
    for n in range(len(radii)+1):
        for s in combinations(range(len(radii)),n):
            if sum(r for i,r in enumerate(radii) if i not in s)<abs(center):
                return n
    return None


def run():
    data,digest=load("T02_RAMAN_HYSTERESIS.json")
    if digest!=PIN: raise ValueError("source mismatch")
    rows=[]
    for loop in data["loops"]:
        h,c=selected_fits(data,loop)
        t=loop["T_K"]
        w=[F(0)]*len(t)
        for i in range(len(t)-1):
            w[i]+=F(t[i+1]-t[i],2);w[i+1]+=F(t[i+1]-t[i],2)
        center=sum(wi*(ci["center"]-hi["center"]) for wi,ci,hi in zip(w,c,h))
        for k in (1,5):
            radii=[k*wi*(ci["center_err"]+hi["center_err"]) for wi,ci,hi in zip(w,c,h)]
            expected=signed_loop(t,[v["center"] for v in h],[v["center"] for v in c],
                       [v["center_err"] for v in h],[v["center_err"] for v in c],k)
            if [center-sum(radii),center+sum(radii)]!=expected["signed_area_range"]:
                raise ValueError("archived audit disagreement")
            p=plan(center,radii)
            if p is not None:
                p["selected_temperatures_K"]=[t[i] for i in p["selected"]]
            rows.append({"spot":loop["spot"],"band":loop["band"],"k":k,"center":center,
                         "original_radius":sum(radii),"plan":p,"reference_minimum":reference(center,radii)})
    return {"schema":"raman-adaptive-area/1","source_sha256":PIN,"rows":rows,
            "assumption":"ideal exact paired difference remeasurement equals archived center; advisory, not acquired evidence"}


class Controls(unittest.TestCase):
    def test_archive(self):
        for r in run()["rows"]:
            p=r["plan"]
            self.assertEqual(None if p is None else len(p["selected"]),r["reference_minimum"])
            if p is not None:
                self.assertTrue(p["range"][0]>0 or p["range"][1]<0)
    def test_exact_grid(self):
        for c in range(-3,4):
            for r in product(range(3),repeat=4):
                p=plan(c,r)
                self.assertEqual(None if p is None else len(p["selected"]),reference(c,r))
    def test_boundary_and_changed_center(self):
        self.assertEqual(plan(2,[2,1])["selected"],[0])
        self.assertIsNone(plan(0,[1,0]))
        # Predicted calibration centered at 2 succeeds; acquired value may
        # instead shift center to zero, which must not be released.
        self.assertEqual(plan(2,[3])["remaining_radius"],0)
        self.assertIsNone(plan(0,[0]))


if __name__=="__main__":
    import sys
    if "--self-test" in sys.argv:
        unittest.main(argv=[sys.argv[0]])
    else:
        print(json.dumps(run(),default=encode,sort_keys=True,indent=2))
