"""Opt-in bounded local quality metrics, without source or raw output."""
import datetime
import math
import sqlite3
from contextlib import closing
from common import safe
import quality_runner

PATH=".ai-toolkit/state/quality-history.sqlite3"
MAX_RUNS=200
STATUSES={"passed","failed","tool-error","memory-limit","timeout","unavailable","not-applicable","skipped-empty-scope","blocked-version-mismatch","blocked-tool-version-mismatch","blocked-missing-fixer-config","probe-required"}

def connect(root,write=False):
    path=safe(root,PATH)
    if not write:
        return sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=5)
    path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(path,timeout=5)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, created TEXT NOT NULL, origin TEXT NOT NULL, passed INTEGER NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS checks(run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE, name TEXT NOT NULL, status TEXT NOT NULL, seconds REAL, blocking INTEGER NOT NULL)")
        db.commit()
    except BaseException:
        db.close()
        raise
    return db

def record(root,result,origin="project"):
    if origin not in ("project","workspace") or result.get("status")!="completed":
        raise ValueError("Only completed quality runs can be recorded")
    checks=[]
    for item in result.get("checks",[]):
        name=item.get("check")
        status=item.get("status")
        if name not in quality_runner.CHECKS or status not in STATUSES:
            raise ValueError("Unknown quality telemetry check or status")
        seconds=item.get("seconds")
        if not isinstance(seconds,(int,float)) or isinstance(seconds,bool) or not math.isfinite(seconds) or seconds<0:
            seconds=None
        checks.append((name,status,seconds,int(item.get("blocks_gate") is True)))
    if not checks:raise ValueError("Empty quality telemetry")
    with closing(connect(root,True)) as db,db:
        row=db.execute("INSERT INTO runs(created,origin,passed) VALUES(?,?,?)",
                       (datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),origin,int(result.get("passed") is True)))
        db.executemany("INSERT INTO checks VALUES(?,?,?,?,?)",[(row.lastrowid,*item) for item in checks])
        db.execute("DELETE FROM runs WHERE id NOT IN (SELECT id FROM runs ORDER BY id DESC LIMIT ?)",(MAX_RUNS,))

def summary(root,limit=20):
    if not isinstance(limit,int) or not 1<=limit<=MAX_RUNS:raise ValueError("History limit must be 1–200")
    result={"schema":1,"retention_runs":MAX_RUNS,"recorded_runs":0,"window_runs":0,"passed_runs":0,"recent":[],"checks":[]}
    if not safe(root,PATH).is_file():return result
    with closing(connect(root)) as db:
        result["recorded_runs"]=db.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
        rows=db.execute("SELECT id,created,origin,passed FROM runs ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
        result["recent"]=[{"id":i,"created":created,"origin":origin,"passed":bool(passed)} for i,created,origin,passed in rows]
        result["window_runs"]=len(rows)
        result["passed_runs"]=sum(row[3] for row in rows)
        groups=db.execute("""SELECT name,COUNT(*),SUM(blocking),AVG(seconds),MAX(seconds)
            FROM checks WHERE run_id IN (SELECT id FROM runs ORDER BY id DESC LIMIT ?)
            GROUP BY name ORDER BY name""",(limit,)).fetchall()
        result["checks"]=[{"check":name,"runs":count,"blocking_runs":blocking,"mean_seconds":round(mean,3) if mean is not None else None,"max_seconds":round(maximum,3) if maximum is not None else None} for name,count,blocking,mean,maximum in groups]
    return result
