"""Fixed-destination HTTPS transport; no caller URL, proxies, redirects or tool traffic."""
import http.client
import ipaddress
import json
import socket
import ssl
import time

import privacy

ENDPOINTS = {"claude": ("api.anthropic.com", "/v1/messages"),
             "codex": ("api.openai.com", "/v1/responses")}
MAX_REQUEST = 128 * 1024
MAX_RESPONSE = 1024 * 1024
TIMEOUT = 20


def addresses(host):
    if host not in {v[0] for v in ENDPOINTS.values()}:
        raise ValueError("Destination not allowed")
    records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    ips = sorted({row[4][0] for row in records})
    if not ips or any(not ipaddress.ip_address(ip).is_global or
                      ipaddress.ip_address(ip).is_multicast for ip in ips):
        raise ValueError("Destination resolution contained a non-public address")
    return ips


class PinnedHTTPS(http.client.HTTPSConnection):
    """Connect to a validated resolved IP while retaining hostname/SNI verification."""
    def connect(self):
        for ip in addresses(self.host):
            raw = None
            try:
                raw = socket.create_connection((ip, 443), timeout=self.timeout)
                self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
                return
            except OSError:
                if raw:
                    raw.close()
        raise OSError("Approved destination unavailable")


def strings(value):
    """Inspect decoded strings, including keys; reject nested or non-JSON input."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def text_only(provider,payload):
    # Defence in depth: the transport itself must not accept tools, attachments,
    # streaming, remote files, previous response IDs or arbitrary endpoint options.
    if provider=="claude":
        if set(payload)!={"model","max_tokens","messages"}:
            return False
        msgs=payload["messages"]
        tokens=payload["max_tokens"]
        return (isinstance(payload["model"],str) and payload["model"].startswith("claude-") and
                type(tokens) is int and 1<=tokens<=2048 and isinstance(msgs,list) and len(msgs)==1 and
                isinstance(msgs[0],dict) and set(msgs[0])=={"role","content"} and
                msgs[0]["role"]=="user" and isinstance(msgs[0]["content"],str))
    tokens=payload.get("max_output_tokens")
    return (set(payload)=={"model","max_output_tokens","input","store"} and
            isinstance(payload["model"],str) and type(tokens) is int and 1<=tokens<=2048 and
            isinstance(payload["input"],str) and payload["store"] is False)

def send(root, provider, payload, key, timeout=TIMEOUT):
    """Only invoked after human approval; no arbitrary endpoints or proxy environment."""
    if type(timeout) is not int or not 1<=timeout<=120:
        raise ValueError("Invalid outbound timeout")
    if provider not in ENDPOINTS or not isinstance(payload, dict):
        raise ValueError("Unsupported provider or request")
    if not text_only(provider,payload):
        return {"status":"blocked-security","reason":"Only fixed text-only request schemas are accepted"}
    # Refuse unknown objects, NaNs, and overlarge payloads before DNS or sockets.
    raw = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",",":")).encode()
    if not raw or len(raw)>MAX_REQUEST:
        raise ValueError("Outbound request exceeds bound")
    checked = privacy.check(root, provider, "\n".join(strings(payload)))
    if not checked["passed"]:
        return {"status":"blocked-security","preflight":checked}
    if not isinstance(key,str) or not 8<=len(key)<=1024 or any(ord(c)<33 or ord(c)>126 for c in key):
        return {"status":"missing-auth"}
    host,path=ENDPOINTS[provider]
    headers={"Content-Type":"application/json","Accept":"application/json"}
    if provider=="claude":
        headers.update({"x-api-key":key,"anthropic-version":"2023-06-01"})
    else:
        headers["Authorization"]="Bearer "+key
    conn=None
    started=time.monotonic()
    try:
        conn=PinnedHTTPS(host,443,timeout=timeout,context=ssl.create_default_context())
        conn.request("POST",path,body=raw,headers=headers)
        response=conn.getresponse()
        # Never follow redirects, parse error bodies or retry a POST.
        if response.status!=200:
            return {"status":"upstream-refused","http_status":response.status}
        if response.getheader("Content-Encoding","identity").casefold()!="identity":
            return {"status":"invalid-response"}
        declared=response.getheader("Content-Length")
        if declared is not None and (not declared.isdecimal() or int(declared)>MAX_RESPONSE):
            return {"status":"oversize-response"}
        data=bytearray()
        while True:
            if time.monotonic()-started>timeout:
                raise TimeoutError("Response deadline")
            chunk=response.read1(min(65536,MAX_RESPONSE+1-len(data)))
            if not chunk:
                break
            data.extend(chunk)
            if len(data)>MAX_RESPONSE:
                return {"status":"oversize-response"}
        obj=json.loads(data)
        if not isinstance(obj,dict):
            return {"status":"invalid-response"}
        return {"status":"ok","data":obj}
    except (OSError,ValueError,http.client.HTTPException):
        return {"status":"transport-failed"}
    finally:
        if conn:
            conn.close()


def describe():
    return {"network":"fixed HTTPS destinations only in this transport",
            "endpoints":[{"provider":k,"host":v[0],"path":v[1]} for k,v in ENDPOINTS.items()],
            "redirects":False,"proxy_environment":False,"agent_network":"none",
            "note":"Not an OS firewall; other processes and native clients are not intercepted."}
