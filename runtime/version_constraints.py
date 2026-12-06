"""Conservative subset of version constraints, not a package-manager solver."""
import re

VERSION=re.compile(r"v?(\d{1,5})(?:\.(\d{1,5}))?(?:\.(\d{1,5}))?")
TOKEN=re.compile(r"(>=|<=|==|!=|>|<|=|\^|~>|~=|~)?\s*(v?\d{1,5}(?:\.\d{1,5}){0,2})(?:\.\*)?")

def version(value):
    if not isinstance(value,str): return None
    m=VERSION.fullmatch(value.strip())
    if not m: return None
    return tuple(int(x or 0) for x in m.groups())

def increment(v,index):
    return tuple(x if i<index else x+1 if i==index else 0 for i,x in enumerate(v))

def parse(expression,ecosystem):
    """Return a conjunction of comparisons or None for unsupported syntax."""
    if not isinstance(expression,str) or len(expression)>160: return None
    expression=expression.strip()
    if expression=="*": return []
    if not expression or "||" in expression or ";" in expression: return None
    comparisons=[]; cursor=0
    for m in TOKEN.finditer(expression):
        gap=expression[cursor:m.start()]
        if cursor==0:
            if gap.strip(): return None
        elif not re.fullmatch(r"(?:\s+|\s*,\s*)",gap):
            return None
        op,raw=m.groups();v=version(raw);parts=len(raw.lstrip("v").split("."))
        if v is None: return None
        wildcard=m.group().endswith(".*")
        if wildcard:
            if op not in (None,"=","==") or parts>2: return None
            comparisons.extend([(">=",v),("<",increment(v,parts-1))])
        elif op=="^" and ecosystem in ("php","node","typescript"):
            index=next((i for i,x in enumerate(v) if x),min(parts-1,2))
            if ecosystem in ("node","typescript"): index=min(index,parts-1)
            comparisons.extend([(">=",v),("<",increment(v,index))])
        elif op=="~" and ecosystem in ("php","node","typescript"):
            index=(0 if parts<3 else 1) if ecosystem=="php" else (0 if parts==1 else 1)
            comparisons.extend([(">=",v),("<",increment(v,index))])
        elif op=="~>" and ecosystem=="terraform" and parts>=2:
            comparisons.extend([(">=",v),("<",increment(v,parts-2))])
        elif op=="~=" and ecosystem=="python" and parts>=2:
            comparisons.extend([(">=",v),("<",increment(v,parts-2))])
        elif op in (None,"=","==") and ecosystem in ("node","typescript") and parts<3:
            comparisons.extend([(">=",v),("<",increment(v,parts-1))])
        elif op in (None,"=","==",">=","<=",">","<","!="):
            comparisons.append(("==" if op in (None,"=","==") else op,v))
        else:
            return None
        cursor=m.end()
    if cursor==0 or expression[cursor:].strip(): return None
    return comparisons

def evaluate(expression,actual,ecosystem):
    if not expression: return "undeclared"
    v=version(actual)
    clauses=parse(expression,ecosystem)
    if clauses is None or v is None: return "unresolved"
    predicates={"==":lambda a,b:a==b,"!=":lambda a,b:a!=b,">=":lambda a,b:a>=b,"<=":lambda a,b:a<=b,">":lambda a,b:a>b,"<":lambda a,b:a<b}
    return "matches" if all(predicates[op](v,x) for op,x in clauses) else "mismatch"

def minimum(expression,ecosystem):
    clauses=parse(expression,ecosystem)
    if not clauses: return None
    bounds=[v for op,v in clauses if op in (">=","==")]
    if not bounds or any(op==">" for op,_ in clauses): return None
    lower=max(bounds)
    label=".".join(map(str,lower))
    return label if evaluate(expression,label,ecosystem)=="matches" else None
