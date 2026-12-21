import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import privacy_sandbox as sb

class SandboxTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        (self.root/"test.txt").write_text("fixture")
        self.image="sha256:"+"a"*64
        self.command=["/bin/cat","/workspace/test.txt"]

    def test_preview_and_digest_no_execution(self):
        with patch("privacy_sandbox.execute_container") as execute:
            p=sb.run(self.root,["test.txt"],self.image,self.command)
            self.assertTrue(p["passed"])
            with self.assertRaises(ValueError):
                sb.run(self.root,["test.txt"],self.image,["/bin/true"],expected=p["sha256"])
            execute.assert_not_called()

    def test_actual_execution_receives_only_detached_selection(self):
        p=sb.plan(self.root,["test.txt"],self.image,self.command)
        def fake(source,private,*args):
            self.assertNotEqual(source,self.root)
            self.assertEqual(list(source.iterdir()),[source/"test.txt"])
            self.assertEqual((source/"test.txt").read_text(),"fixture")
            return {"status":"ok","exit":0,"output":"fixture"}
        with patch("privacy_sandbox.execute_container",side_effect=fake):
            result=sb.run(self.root,["test.txt"],self.image,self.command,expected=p["sha256"])
        self.assertEqual(result["status"],"ok")
        self.assertEqual(result["network"],"none")

    def test_hardened_arguments_no_host_socket_or_credentials(self):
        args=sb.create_args("fixture",self.image,self.command,self.root,sb.limits())
        for flag,value in (("--network","none"),("--cap-drop","ALL"),("--pull","never"),
                           ("--security-opt","no-new-privileges"),("--log-driver","none")):
            self.assertEqual(args[args.index(flag)+1],value)
        self.assertIn("--read-only",args)
        self.assertNotIn("--privileged",args)
        self.assertEqual(args.count("--mount"),1)
        self.assertNotIn("docker.sock"," ".join(args))
        with self.assertRaises(ValueError):
            sb.plan(self.root,["test.txt"],"latest",self.command)

    def test_engine_must_be_rootless_and_limits_enforced(self):
        good={"SecurityOptions":["name=rootless","name=seccomp,profile=builtin"],"CgroupVersion":"2","MemoryLimit":True,
              "CpuCfsQuota":True,"PidsLimit":True}
        image=[{"Id":self.image,"Config":{"Volumes":None}}]
        with patch("privacy_sandbox.control",side_effect=[json.dumps(good),json.dumps(image)]):
            sb.verify_engine([],{},self.image)
        for key in ("SecurityOptions","CgroupVersion","PidsLimit"):
            with patch("privacy_sandbox.control",return_value=json.dumps({**good,key:None})):
                with self.assertRaises(ValueError):
                    sb.verify_engine([],{},self.image)

    def test_inspection_failure_prevents_start_and_cleans(self):
        with patch("privacy_sandbox.docker_context",return_value=([],{})), \
                patch("privacy_sandbox.verify_engine"), patch("privacy_sandbox.control") as ctl, \
                patch("privacy_sandbox.verify_created",side_effect=ValueError("unsafe")), \
                patch("privacy_sandbox.bounded_start") as start:
            with self.assertRaises(ValueError):
                sb.execute_container(self.root,self.root,self.image,self.command,sb.limits())
            start.assert_not_called()
            self.assertEqual(ctl.call_args.args[2][:3],["rm","-f","-v"])
