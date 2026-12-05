"""Explicit synthetic MCP initialization probe for the fixed Context7 endpoint."""
import json
import urllib.request
import urllib.error

URL="https://mcp.context7.com/mcp"

def probe(execute=False):
    result={"endpoint":URL,"method":"initialize","status":"preview","note":"No source or credentials sent; only MCP handshake."}
    if not execute:return result
    payload=json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"php-ai-toolkit","version":"3.0.0"}}}).encode()
    request=urllib.request.Request(URL,data=payload,headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream"})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    try:
        with urllib.request.build_opener(NoRedirect).open(request,timeout=10) as response:
            if "text/event-stream" in response.headers.get("Content-Type",""):
                value=None
                for _ in range(50):
                    line=response.readline(65537)
                    if len(line)>65536: raise ValueError("Oversized MCP response")
                    if not line:break
                    if line.startswith(b"data:"):
                        candidate=json.loads(line[5:])
                        if isinstance(candidate,dict) and candidate.get("id")==1:
                            value=candidate
                            break
            else:
                raw=response.read(65537)
                if len(raw)>65536:raise ValueError("Oversized MCP response")
                value=json.loads(raw)
            if isinstance(value,dict) and value.get("id")==1 and isinstance(value.get("result"),dict) and value["result"].get("protocolVersion"):
                result.update(status="initialized",protocol=value["result"]["protocolVersion"])
            else:result["status"]="unexpected-response"
    except (OSError,ValueError,urllib.error.URLError): result["status"]="unavailable-or-invalid"
    return result
