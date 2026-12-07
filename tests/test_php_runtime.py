"""Local and simulated Docker adapter contracts; no live daemon required."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import php_runtime as rt
import quality_runner
import environments

class PhpRuntimeTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        (self.root/"compose.yaml").write_text("services: {}\n")
        (self.root/"composer.json").write_text('{"require":{"php":">=8.4"}}')
        self.selection={"mode":"compose","service":"php","workdir":"/app"}
        self.cid="a"*64
    def mounts(self,root=None):
        return [{"Type":"bind","Destination":"/app","Source":str(root or self.root)}]
    def ready(self):
        return {"mode":"compose","status":"ready","binary":"/usr/bin/docker","id":self.cid,"workdir":"/app","version":"8.5.2","mount_verified":True}
    def fake_output(self,root,cmd,timeout=10):
        self.assertIn("unix:///var/run/docker.sock",cmd)
        if "ps" in cmd:return self.cid
        if "inspect" in cmd:return json.dumps(self.cid)+" true "+json.dumps(self.mounts())
        self.assertEqual(cmd[-4:],["php","-n","-r","echo PHP_VERSION;"])
        return "8.5.2"
    def test_preview_never_contacts_daemon(self):
        with patch("php_runtime._call") as call:
            p=rt.select(self.root,self.selection)
            self.assertEqual(p["status"],"probe-required")
            r=quality_runner.run(self.root,["lint","phpstan"],php_selection=self.selection)
            self.assertEqual([x["status"] for x in r["checks"]],["probe-required","probe-required"])
            self.assertIsNone(r["environment"]["languages"]["php"]["runtime"])
            call.assert_not_called()
    def test_compose_probe_and_mount(self):
        with patch("php_runtime.shutil.which",return_value="/usr/bin/docker"),patch("php_runtime._socket_available",return_value=True),patch("php_runtime._output",side_effect=self.fake_output):
            r=rt.select(self.root,self.selection,True)
        self.assertEqual(r["status"],"ready")
        self.assertEqual(r["version"],"8.5.2")
        self.assertTrue(r["mount_verified"])
        with self.assertRaises(ValueError):rt.verify_mounts(self.root,"/app",self.mounts(self.root/"other"))
        with self.assertRaises(ValueError):rt.verify_mounts(self.root,"/app",self.mounts()+[{"Type":"volume","Destination":"/app/src"}])
        rt.verify_mounts(self.root,"/app",self.mounts()+[{"Type":"volume","Destination":"/app/vendor"}])
    def test_ambiguous_service_and_wrong_mount_fail_closed(self):
        with patch("php_runtime.shutil.which",return_value="/usr/bin/docker"),patch("php_runtime._socket_available",return_value=True),patch("php_runtime._output",return_value=self.cid+"\n"+"b"*64):
            self.assertEqual(rt.select(self.root,self.selection,True)["status"],"unavailable")
        raw=json.dumps(self.cid)+" true "+json.dumps(self.mounts(self.root/"other"))
        with patch("php_runtime.shutil.which",return_value="/usr/bin/docker"),patch("php_runtime._socket_available",return_value=True),patch("php_runtime._output",return_value=raw) as call:
            r=rt.select(self.root,{"mode":"docker","container":"php","workdir":"/app"},True)
            self.assertEqual(r["status"],"unavailable")
            self.assertEqual(call.call_count,1)
    def test_container_actual_version_not_host(self):
        with patch("environments.probe",return_value="8.2.0"):
            r=environments.inspect(self.root,["php"],self.ready())
        self.assertEqual(r["languages"]["php"]["runtime"],"8.5.2")
        self.assertEqual(r["languages"]["php"]["status"],"observed")
        (self.root/"composer.json").write_text('{"require":{"php":"~8.4.0"}}')
        with patch("php_runtime.select",return_value=self.ready()),patch("php_runtime.lint") as lint:
            result=quality_runner.run(self.root,["lint"],True,php_selection=self.selection)
            self.assertEqual(result["checks"][0]["status"],"blocked-version-mismatch")
            lint.assert_not_called()
    def test_vendor_tool_only_in_container(self):
        responses=[subprocess.CompletedProcess([],0,b"",b""),subprocess.CompletedProcess([],0,b"result",b"")]
        with patch("php_runtime._call",side_effect=responses) as call:
            p=rt.run_tool(self.root,self.ready(),"phpstan")
            self.assertEqual(p.returncode,0)
            self.assertIn("vendor/bin/phpstan",call.call_args_list[1].args[1])
            self.assertFalse((self.root/"vendor").exists())
        with patch("php_runtime._call",return_value=subprocess.CompletedProcess([],1,b"",b"")):
            self.assertIsNone(rt.run_tool(self.root,self.ready(),"phpunit"))
    def test_lint_uses_exact_host_bytes(self):
        raw=b"<?php echo 1;\n"
        (self.root/"a.php").write_bytes(raw)
        with patch("php_runtime.tracked",return_value=["a.php"]),patch("php_runtime._call",return_value=subprocess.CompletedProcess([],0,b"",b"")) as call:
            result=rt.lint(self.root,self.ready())
        self.assertEqual(result["checked"],1)
        self.assertEqual(call.call_args.args[-1],raw)
        self.assertIn("-i",call.call_args.args[1])
        self.assertEqual(call.call_args.args[1][-3:],["php","-n","-l"])
    def test_network_audit_denied_before_probe(self):
        with patch("php_runtime.select") as choose:
            with self.assertRaises(ValueError):quality_runner.run(self.root,["composer-audit"],True,php_selection=self.selection)
            choose.assert_not_called()
    def test_invalid_selection(self):
        with self.assertRaises(ValueError):rt.select(self.root,{"mode":"docker","container":"--bad","workdir":"/app"})
        with self.assertRaises(ValueError):rt.select(self.root,{"mode":"compose","service":"php","workdir":"/app/../etc"})
        (self.root/"compose.yml").write_text("services: {}")
        with self.assertRaises(ValueError):rt.select(self.root,self.selection)

    def test_compose_workdir_inferred_from_running_container(self):
        def output(root,cmd,timeout=10):
            if "{{json .Config.WorkingDir}}" in cmd:return json.dumps("/app")
            return self.fake_output(root,cmd,timeout)
        selection={"mode":"compose","service":"php"}
        with patch("php_runtime.shutil.which",return_value="/usr/bin/docker"),patch("php_runtime._socket_available",return_value=True),patch("php_runtime._output",side_effect=output):
            result=rt.select(self.root,selection,True)
            self.assertEqual(result["status"],"ready")
            self.assertEqual(result["workdir"],"/app")
            self.assertTrue(result["mount_verified"])
        with patch("php_runtime._call") as call:
            self.assertEqual(rt.select(self.root,selection)["status"],"probe-required")
            call.assert_not_called()

    def test_phpstan_memory_and_diagnostics(self):
        self.assertIn("--memory-limit=512M",rt.tool_command(self.ready(),"phpstan"))
        self.assertIn("--memory-limit=1G",rt.tool_command({**self.ready(),"memory":"1G"},"phpstan"))
        with self.assertRaises(ValueError):rt.memory_limit("unlimited")
        p=subprocess.CompletedProcess([],1,b"",b"Allowed memory size exhausted")
        self.assertEqual(quality_runner.process_result("phpstan",p)["status"],"memory-limit")
        payload={"files":{"src/A.php":{"messages":[{"line":1,"message":"Fixture"}]*12}},"errors":[]}
        p=subprocess.CompletedProcess([],1,json.dumps(payload).encode(),b"")
        result=quality_runner.process_result("phpstan",p)
        self.assertEqual(result["status"],"failed")
        self.assertEqual(len(result["diagnostics"]),10)
        p=subprocess.CompletedProcess([],1,b"invalid",b"")
        self.assertEqual(quality_runner.process_result("phpstan",p)["status"],"tool-error")

    def test_fixer_diagnostics_exclude_diff(self):
        p=subprocess.CompletedProcess([],8,b'{"files":[{"name":"src/A.php","diff":"fixture"}]}',b"")
        self.assertEqual(quality_runner.process_result("php-cs-fixer",p)["diagnostics"],[{"file":"src/A.php"}])
