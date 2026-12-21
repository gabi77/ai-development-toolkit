import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import privacy, privacy_network as net

class NetworkTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        privacy.configure(self.root,"internal",["claude","codex"],True)

    def test_dns_filters_private_mixed_and_unknown(self):
        def row(ip): return (socket.AF_INET,socket.SOCK_STREAM,6,"",(ip,443))
        for ip in ("127.0.0.1","169.254.169.254","10.0.0.1","100.64.0.2","224.0.0.1"):
            with patch("privacy_network.socket.getaddrinfo",return_value=[row("8.8.8.8"),row(ip)]):
                with self.assertRaises(ValueError): net.addresses("api.openai.com")
        with patch("privacy_network.socket.getaddrinfo") as dns:
            with self.assertRaises(ValueError): net.addresses("example.com")
            dns.assert_not_called()

    def test_no_transport_on_policy_or_data_failure(self):
        with patch("privacy_network.PinnedHTTPS") as conn:
            result=net.send(self.root,"claude",{"model":"claude-fixture","max_tokens":20,"messages":[{"role":"user","content":"DB_PASSWORD=synthetic-fixture"}]},"fixture-key")
            self.assertEqual(result["status"],"blocked-security")
            privacy.configure(self.root,"critical",[],True)
            self.assertEqual(net.send(self.root,"claude",{"model":"claude-fixture","max_tokens":20,"messages":[{"role":"user","content":"safe"}]},"fixture-key")["status"],"blocked-security")
            conn.assert_not_called()

    def test_fixed_post_redirect_refused_and_no_retry(self):
        with patch("privacy_network.PinnedHTTPS") as cls:
            conn=cls.return_value
            conn.getresponse.return_value.status=307
            result=net.send(self.root,"codex",{"model":"gpt-fixture","input":"safe","max_output_tokens":20,"store":False},"fixture-key")
            self.assertEqual(result["status"],"upstream-refused")
            self.assertEqual(cls.call_args.args[:2],("api.openai.com",443))
            self.assertEqual(conn.request.call_args.args,("POST","/v1/responses"))
            conn.request.assert_called_once()
            conn.getresponse.return_value.read1.assert_not_called()

    def test_bounded_success_and_error(self):
        with patch("privacy_network.PinnedHTTPS") as cls:
            resp=cls.return_value.getresponse.return_value
            resp.status=200
            resp.getheader.side_effect=lambda name,default=None: default
            resp.read1.side_effect=[b'{"output":[]}',b'']
            self.assertEqual(net.send(self.root,"codex",{"model":"gpt-fixture","input":"safe","max_output_tokens":20,"store":False},"fixture-key")["status"],"ok")
            resp.getheader.side_effect=lambda name,default=None: "99999999" if name=="Content-Length" else default
            self.assertEqual(net.send(self.root,"codex",{"model":"gpt-fixture","input":"safe","max_output_tokens":20,"store":False},"fixture-key")["status"],"oversize-response")

    def test_pins_resolution_and_retains_sni(self):
        client=net.PinnedHTTPS("api.anthropic.com",443)
        with patch("privacy_network.addresses",return_value=["8.8.8.8"]), \
                patch("privacy_network.socket.create_connection") as connect, \
                patch.object(client._context,"wrap_socket") as tls:
            client.connect()
            self.assertEqual(connect.call_args.args[0],("8.8.8.8",443))
            self.assertEqual(tls.call_args.kwargs["server_hostname"],"api.anthropic.com")


    def test_reject_direct_transport_tool_schema(self):
        with patch("privacy_network.PinnedHTTPS") as conn:
            body={"model":"gpt-fixture","input":"safe","max_output_tokens":20,"store":False,
                  "tools":[{"type":"web_search"}]}
            self.assertEqual(net.send(self.root,"codex",body,"fixture-key")["status"],"blocked-security")
            conn.assert_not_called()
