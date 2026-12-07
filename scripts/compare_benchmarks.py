#!/usr/bin/env python3
"""Compare matching synthetic benchmark reports; threshold enforcement is explicit."""
import argparse
import json
import math
import sys
from pathlib import Path

METRICS=(("evidence","median_seconds"),("evidence","peak_python_bytes"),
         ("install","seconds"),("install","peak_rss_native_units"),
         ("update_preview","seconds"),("update_preview","peak_rss_native_units"),
         ("update_apply","seconds"),("update_apply","peak_rss_native_units"))

def number(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:
        raise ValueError("Invalid benchmark metric")
    return value

def indexed(report):
    if report.get("schema")!=1:raise ValueError("Unsupported benchmark report schema")
    rows=report.get("results")
    if not isinstance(rows,list) or not 1<=len(rows)<=5:raise ValueError("Invalid benchmark results")
    result={}
    for row in rows:
        n=row["source_files"]
        if type(n)!=int or not 1<=n<=50000 or n in result:raise ValueError("Invalid or duplicate fixture size")
        if row["evidence"]["tracked_files"]!=n+1:raise ValueError("Unexpected inventory count")
        result[n]=row
    return result

def compare(baseline,current,threshold=None):
    if threshold is not None:number(threshold)
    for field in ("python","platform","rss_unit"):
        if not isinstance(baseline.get(field),str) or not baseline[field] or baseline[field]!=current.get(field):
            raise ValueError("Incompatible benchmark "+field)
    old,new=indexed(baseline),indexed(current)
    if old.keys()!=new.keys():raise ValueError("Benchmark fixture sizes differ")
    metrics=[]
    for n in sorted(old):
        for section,key in METRICS:
            a=number(old[n][section][key])
            b=number(new[n][section][key])
            delta=(b-a)/a*100 if a else None
            if delta is not None and not math.isfinite(delta):raise ValueError("Invalid comparison")
            exceeds=None if threshold is None or delta is None else delta>threshold
            metrics.append({"source_files":n,"metric":section+"."+key,"baseline":a,"current":b,
                            "change_percent":round(delta,3) if delta is not None else None,"exceeds_threshold":exceeds})
    regressions=sum(m["exceeds_threshold"] is True for m in metrics)
    incomparable=sum(m["change_percent"] is None for m in metrics)
    return {"schema":1,"baseline_version":baseline.get("version"),"current_version":current.get("version"),
            "threshold_percent":threshold,"regressions":regressions,"incomparable_metrics":incomparable,
            "passed":None if threshold is None else regressions==0 and incomparable==0,"metrics":metrics,
            "note":"Compare runs on the same machine and with the same fixture/repeat settings. Matching report metadata does not prove identical hardware or load."}

def read(path):
    if path.stat().st_size>1024*1024:raise ValueError("Benchmark report exceeds 1 MiB")
    return json.loads(path.read_text(encoding="utf-8"))

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline",type=Path)
    parser.add_argument("current",type=Path)
    parser.add_argument("--max-regression-percent",type=float,default=None)
    args=parser.parse_args(argv)
    try: result=compare(read(args.baseline),read(args.current),args.max_regression_percent)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError) as exc:
        print("Invalid benchmark comparison: "+str(exc),file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,allow_nan=False))
    return 1 if result["passed"] is False else 0

if __name__=="__main__":
    sys.exit(main())
