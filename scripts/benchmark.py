#!/usr/bin/env python3
"""Isolated synthetic repository benchmarks. No existing project is modified."""
import argparse
import json
import os
import resource
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import quality_selection

def git(root,*args):
    subprocess.run(["git","-C",str(root),*args],check=True,capture_output=True,timeout=120)

def fixture(root,count):
    git(root,"init","-q")
    (root/"composer.json").write_text('{"require":{"php":">=8.4"}}')
    for i in range(count):
        folder=root/"src"/str(i//1000)
        folder.mkdir(parents=True,exist_ok=True)
        (folder/f"file_{i}.php").write_bytes(b"<?php\n")
    git(root,"add","--","src","composer.json")

def measure_evidence(root,repeats):
    times=[]
    peaks=[]
    for _ in range(repeats):
        tracemalloc.start()
        start=time.perf_counter()
        try:
            result=quality_selection.evidence(root)
            times.append(time.perf_counter()-start)
            peaks.append(tracemalloc.get_traced_memory()[1])
        finally:
            tracemalloc.stop()
    return {"median_seconds":statistics.median(times),"max_seconds":max(times),"peak_python_bytes":max(peaks),"tracked_files":result["tracked_files"]}

def installer(root,mode,apply):
    # A fresh child measures its own peak RSS (Linux KiB), not cumulative parent RSS.
    code="import json,resource,sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); import toolkit; result=toolkit.main(sys.argv[2],sys.argv[3:]); print('BENCHMARK_RSS='+str(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)); sys.exit(result or 0)"
    args=[sys.executable,"-B","-c",code,str(ROOT/"scripts"),mode,str(root)]
    if mode=="install":args+=["--layout","central","--engines","claude","--skills","none","--agents","reviewer","--components","memory"]
    if apply:args.append("--apply")
    start=time.perf_counter()
    p=subprocess.run(args,capture_output=True,text=True,timeout=120)
    seconds=time.perf_counter()-start
    if p.returncode:raise RuntimeError(mode+" failed: "+p.stdout[-1000:]+p.stderr[-1000:])
    rss=[line for line in p.stdout.splitlines() if line.startswith("BENCHMARK_RSS=")]
    if len(rss)!=1:raise RuntimeError("Installer memory measurement missing")
    return {"seconds":seconds,"peak_rss_native_units":int(rss[0].split("=")[1])}

def benchmark(count,repeats=3):
    with tempfile.TemporaryDirectory(prefix="toolkit-benchmark-") as tmp:
        root=Path(tmp).resolve()
        fixture(root,count)
        evidence=measure_evidence(root,repeats)
        if evidence["tracked_files"]!=count+1:raise RuntimeError("Unexpected inventory count")
        install=installer(root,"install",True)
        manifest=root/".ai-toolkit/manifest.json"
        if not manifest.is_file():raise RuntimeError("Installation manifest missing")
        before=manifest.read_bytes()
        preview=installer(root,"update",False)
        if manifest.read_bytes()!=before:raise RuntimeError("Update preview modified manifest")
        update=installer(root,"update",True)
        if (root/"src/0/file_0.php").read_bytes()!=b"<?php\n":raise RuntimeError("Project source changed")
        return {"source_files":count,"evidence":evidence,"install":install,"update_preview":preview,"update_apply":update}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes",nargs="+",type=int,default=[1000,10000,50000])
    parser.add_argument("--repeats",type=int,default=3)
    args=parser.parse_args(argv)
    if not 1<=args.repeats<=10 or len(args.sizes)>5 or any(not 1<=n<=50000 for n in args.sizes):
        parser.error("Use 1–50000 files, at most five sizes and 1–10 repeats")
    report={"schema":1,"version":(ROOT/"VERSION").read_text().strip(),"python":sys.version.split()[0],"platform":sys.platform,
            "rss_unit":"KiB" if sys.platform.startswith("linux") else "platform-dependent","results":[benchmark(n,args.repeats) for n in args.sizes]}
    print(json.dumps(report,indent=2))
    return 0

if __name__=="__main__":
    sys.exit(main())
