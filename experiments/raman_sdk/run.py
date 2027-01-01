"""Compute bounded signed Raman loop observables from paired measured fits.

Examples (from the thermodynamics repository root, with SDK installed):
  python3.12 -B -m experiments.raman_sdk.run --archive
  python3.12 -B -m experiments.raman_sdk.run --input cycle.json --k 5

The input is a measurement record, NOT a device command or physical model.
"""
import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from recognition_sdk import (
    __version__, Axis, Schema, identity_view, make_view, compile_readout,
    box_read, verify_engine_sources,
)

SDK_CHECKOUT = "2b09fb4cf5a0817c79df886dc9b92303f122d8f8"
SDK_BASELINE = "cf0b368ff476c187e0c45db598b3f78c9ce4ad05"
THERMO_BASE = "b3b105457910b9e682b99f755f7e5e7dc4ec3f16"
ARCHIVE_SHA256 = "278adbe87a3a1c736ac44349146191c17ab5b514370111c55ecfc4ece7b7ed4b"
RESPONSE_UNIT = "cm^-1"
TEMP_UNIT = "K"
AREA_UNIT = "cm^-1*K"


def exact(v):
    if type(v) not in (int, str, F):
        raise ValueError("exact integer, decimal/rational text or Fraction required")
    return F(v)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def invalid_constant(value):
    raise ValueError("nonfinite numeric input: " + value)


def decode(raw):
    return json.loads(raw, parse_float=F, parse_constant=invalid_constant,
                      object_pairs_hook=unique_object)


def sdk_pin():
    verified = verify_engine_sources()
    if __version__ != "1.0.0rc1" or verified != SDK_BASELINE:
        raise ValueError("Unexpected SDK baseline; review and re-pin explicitly")
    return verified


def abs_interval(interval):
    lo, hi = interval
    return (F(0) if lo <= 0 <= hi else min(abs(lo), abs(hi)), max(abs(lo), abs(hi)))


def excludes_zero(interval):
    return not interval[0] <= 0 <= interval[1]


def analyze(record, k):
    """Exact finite readout for one matched cycle; no inference of mechanism."""
    if type(record) is not dict or record.get("schema") != "raman-paired-cycle/1":
        raise ValueError("expected raman-paired-cycle/1 record")
    label = record["record_id"]
    if type(label) is not str or not label:
        raise ValueError("nonempty record_id required")
    if record["temperature_unit"] != TEMP_UNIT or record["response_unit"] != RESPONSE_UNIT:
        raise ValueError("explicit K grid and cm^-1 response required; no unit inference")
    t = tuple(map(exact, record["temperatures_K"]))
    n = len(t)
    if not 2 <= n <= 16 or t[0] <= 0 or any(a >= b for a,b in zip(t,t[1:])):
        raise ValueError("2..16 strictly increasing positive matched temperatures required")
    k = exact(k)
    if k < 0:
        raise ValueError("nonnegative uncertainty multiplier required")
    readings = []
    errors = []
    for branch in ("heating", "cooling"):
        points = record[branch]
        if type(points) is not list or len(points) != n:
            raise ValueError("one fit per matched temperature required on both branches")
        for point in points:
            if type(point) is not dict or set(point) != {"center", "error"}:
                raise ValueError("each fit must contain center and nonnegative error")
            c,e = exact(point["center"]), exact(point["error"])
            if e < 0:
                raise ValueError("negative fit error")
            readings.append(c)
            errors.append(e)
    bounds = tuple((c-k*e,c+k*e) for c,e in zip(readings,errors))
    carrier = Schema("raman/paired-fits", tuple(Axis(f"{branch}:{i}", RESPONSE_UNIT)
                 for branch in ("heating","cooling") for i in range(n)))
    source = identity_view(carrier)
    rows = tuple(tuple(int(j==i+n)-int(j==i) for j in range(2*n)) for i in range(n))
    gap_view = make_view(carrier,"paired-gaps",tuple(Axis(f"gap:{i}",RESPONSE_UNIT)
                         for i in range(n)),rows)
    span = t[-1]-t[0]
    weights = [F(0)]*n
    for i in range(n-1):
        w = (t[i+1]-t[i])/2
        weights[i]+=w
        weights[i+1]+=w
    normalized = tuple(w/span for w in weights)
    # The SDK's homogeneous-unit view computes a dimensionally valid weighted
    # mean. Multiplying by the explicit K span outside the SDK gives cm^-1*K.
    mean_row = tuple(sum((w*r[j] for w,r in zip(normalized,rows)),F(0)) for j in range(2*n))
    summary = make_view(carrier,"return-turnaround-mean",
                        tuple(Axis(x,RESPONSE_UNIT) for x in ("return","turnaround","mean")),
                        (rows[0],rows[-1],mean_row))
    vals = compile_readout(source,summary).read(label,tuple(readings),
                     units=(RESPONSE_UNIT,)*(2*n)).value.fractions()
    intervals = box_read(summary,bounds)
    gap_vals = compile_readout(source,gap_view).read(label,tuple(readings),
                     units=(RESPONSE_UNIT,)*(2*n)).value.fractions()
    gap_intervals = box_read(gap_view,bounds)
    folded_intervals = tuple(abs_interval(x) for x in gap_intervals)
    area = vals[2]*span
    area_interval = tuple(x*span for x in intervals[2])
    return {
        "record_id":label,"k":k,"temperatures_K":t,
        "return_gap":vals[0],"return_gap_range":intervals[0],
        "turnaround_gap":vals[1],"turnaround_gap_range":intervals[1],
        "signed_area":area,"signed_area_range":area_interval,
        "folded_grid_area":sum((w*abs(x) for w,x in zip(weights,gap_vals)),F(0)),
        "folded_grid_area_range":tuple(sum((w*r[j] for w,r in zip(weights,folded_intervals)),F(0)) for j in (0,1)),
        "return_status":"NONCLOSURE_WITHIN_BOX" if excludes_zero(intervals[0]) else "CLOSURE_COMPATIBLE",
        "area_status":"SIGNED_AREA_EXCLUDES_ZERO" if excludes_zero(area_interval) else "SIGNED_AREA_UNRESOLVED",
        "units":{"gap":RESPONSE_UNIT,"area":AREA_UNIT,"temperature":TEMP_UNIT},
        "physical_reversibility":"NOT_ESTABLISHED_BY_THIS_READOUT",
    }


def make_record(label,temps,h,c):
    def points(fits):
        return [{"center":v["center"],"error":v["center_err"]} for v in fits]
    return {"schema":"raman-paired-cycle/1","record_id":label,
            "temperature_unit":TEMP_UNIT,"response_unit":RESPONSE_UNIT,
            "temperatures_K":temps,"heating":points(h),"cooling":points(c)}


def archive():
    # Reuse only the existing archive file selector; independent arithmetic
    # comparison against the legacy signed_loop is mandatory.
    from scripts.run_retained_response_audit import selected_fits, signed_loop
    root = Path(__file__).resolve().parents[2]
    raw = (root/"results"/"T02_RAMAN_HYSTERESIS.json").read_bytes()
    if sha256(raw).hexdigest()!=ARCHIVE_SHA256:
        raise ValueError("archived certificate file hash changed")
    data = decode(raw)
    result=[]
    for loop in data["loops"]:
        h,c=selected_fits(data,loop)
        record=make_record(f"archive-spot{loop['spot']}-{loop['band']}",loop["T_K"],h,c)
        for k in (1,5):
            output=analyze(record,k)
            expected=signed_loop(loop["T_K"],[v["center"] for v in h],[v["center"] for v in c],
                                  [v["center_err"] for v in h],[v["center_err"] for v in c],k)
            for key,value in expected.items():
                if type(value) is list:
                    value=tuple(value)
                if output[key]!=value:
                    raise RuntimeError("legacy comparison mismatch: "+key)
            result.append({"spot":loop["spot"],"band":loop["band"],**output,"legacy_exact_match":True})
    return result


def encode(v):
    if isinstance(v,F):
        return str(v)
    raise TypeError(type(v).__name__)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--archive",action="store_true",help="replay existing archived paired Raman fits")
    mode.add_argument("--input",type=Path,help="new paired fit JSON (no physical actuation)")
    parser.add_argument("--k",help="deterministic fit-error multiplier for --input (default 5)")
    args=parser.parse_args(argv)
    verified=sdk_pin()
    result={"schema":"raman-sdk-experiment/1","sdk_version":__version__,
            "sdk_engine_baseline":verified,"sdk_checkout_reference":SDK_CHECKOUT,
            "thermo_base_reference":THERMO_BASE,
            "uncertainty_scope":"conditional deterministic rectangular error multipliers, not confidence regions",
            "claim_boundary":"Fit-level readout only. Not a raw spectral refit, new measurement, physical mechanism, or proof of reversible curvature."}
    if args.archive:
        if args.k is not None:
            parser.error("--archive uses its fixed 1 and 5 multipliers")
        result.update(mode="archived_fit_replay",source_sha256=ARCHIVE_SHA256,rows=archive())
    else:
        raw=args.input.read_bytes()
        result.update(mode="caller_supplied_fits",source_sha256=sha256(raw).hexdigest(),
                      rows=[analyze(decode(raw),args.k if args.k is not None else "5")])
    print(json.dumps(result,default=encode,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
