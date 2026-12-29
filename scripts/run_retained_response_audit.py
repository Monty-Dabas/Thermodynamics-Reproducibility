"""Exact bounded-noise audits of frozen T01D/T02 certificates (not new fits)."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("T01D_FINAL_CERTIFICATE.json", "T02_RAMAN_HYSTERESIS.json")

def load(name):
    raw = (ROOT/"results"/name).read_bytes()
    return json.loads(raw,parse_float=F), hashlib.sha256(raw).hexdigest()

def bounds(center,err,k):
    if err<0 or k<0:
        raise ValueError("negative radius")
    return center-k*err,center+k*err

def plucker(b):
    return b[0]*b[5]-b[1]*b[4]+b[2]*b[3]

def plucker_box(values,errors,k):
    if len(values)!=6 or len(errors)!=6:
        raise ValueError("six pair readings required")
    box=[bounds(x,e,k) for x,e in zip(values,errors)]
    corners=[(plucker(c),c) for c in product(*box)]
    low,high=min(corners),max(corners)
    return {"range":[low[0],high[0]],"min_corner":low[1],"max_corner":high[1],
            "status":"ZERO_COMPATIBLE" if low[0]<=0<=high[0] else "ZERO_EXCLUDED"}

def abs_bounds(lo,hi):
    return (0 if lo<=0<=hi else min(abs(lo),abs(hi)),max(abs(lo),abs(hi)))

def signed_loop(temps,heating,cooling,heating_error,cooling_error,k):
    n=len(temps)
    if n<2 or any(len(a)!=n for a in (heating,cooling,heating_error,cooling_error)) or any(a>=b for a,b in zip(temps,temps[1:])):
        raise ValueError("matched ordered temperature grid required")
    w=[F(0)]*n
    for i in range(n-1):
        h=F(temps[i+1]-temps[i],2)
        w[i]+=h; w[i+1]+=h
    d=[c-h for h,c in zip(heating,cooling)]
    if any(e<0 for e in heating_error+cooling_error):
        raise ValueError("negative fit error")
    intervals=[bounds(x,e+f,k) for x,e,f in zip(d,heating_error,cooling_error)]
    lo=sum(wi*l for wi,(l,u) in zip(w,intervals))
    hi=sum(wi*u for wi,(l,u) in zip(w,intervals))
    folded=[abs_bounds(l,u) for l,u in intervals]
    return {"signed_area":sum(wi*x for wi,x in zip(w,d)),
            "signed_area_range":[lo,hi],
            "folded_grid_area":sum(wi*abs(x) for wi,x in zip(w,d)),
            "folded_grid_area_range":[sum(wi*l for wi,(l,u) in zip(w,folded)),
                                     sum(wi*u for wi,(l,u) in zip(w,folded))],
            "return_gap":d[0],"return_gap_range":intervals[0],
            "turnaround_gap_range":intervals[-1],
            "return_status":"NONCLOSURE_WITHIN_BOX" if not intervals[0][0]<=0<=intervals[0][1] else "CLOSURE_COMPATIBLE",
            "area_status":"SIGNED_AREA_EXCLUDES_ZERO" if not lo<=0<=hi else "SIGNED_AREA_UNRESOLVED"}

def selected_fits(data,loop):
    def get(branch,t):
        matches=[r for r in data["fits"] if r["spot"]==loop["spot"] and r["branch"]==branch and r["T_K"]==t]
        if t==300:
            matches=[r for r in matches if r["file"]==loop["file_300K_"+branch]]
        if len(matches)!=1: raise ValueError("ambiguous archived fit")
        return matches[0][loop["band"]]
    out=[]
    for branch in ("heating","cooling"):
        out.append([get(branch,t) for t in loop["T_K"]])
    return out

def run():
    t1,h1=load(SOURCES[0])
    d=t1["extended_channel_test"]
    if d["pair_order"]!=["12","13","14","23","24","34"]:
        raise ValueError("unexpected bracket order")
    t2,h2=load(SOURCES[1])
    result={"schema":"bounded-recognition-audit/1","source_byte_sha256":dict(zip(SOURCES,[h1,h2])),
            "bounds":"multiples of archived errors, conditional deterministic boxes; not confidence regions",
            "t01d":[{"k":k,**plucker_box(d["pair_values"],d["pair_standard_errors"],k)} for k in (1,5)],
            "t02":[]}
    for loop in t2["loops"]:
        h,c=selected_fits(t2,loop)
        for k in (1,5):
            result["t02"].append({"spot":loop["spot"],"band":loop["band"],"k":k,
                **signed_loop(loop["T_K"],[r["center"] for r in h],[r["center"] for r in c],
                              [r["center_err"] for r in h],[r["center_err"] for r in c],k)})
    return result

def encode(x):
    if isinstance(x,F): return str(x)
    raise TypeError(type(x))

if __name__=="__main__":
    print(json.dumps(run(),default=encode,sort_keys=True,indent=2))
