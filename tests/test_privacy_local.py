import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import privacy, privacy_local as local

class LocalTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.model=self.root/"model.gguf"
        self.model.write_bytes(b"GGUFsynthetic")
        self.model.chmod(0o600)
        self.sha=hashlib.sha256(self.model.read_bytes()).hexdigest()
        (self.root/"brief.md").write_text("DB_PASSWORD=synthetic-fixture")
        self.image="sha256:"+"a"*64
        privacy.configure(self.root,"confidential",[],True)

    def invoke(self,**kwargs):
        return local.run(self.root,"brief.md",self.image,self.model,self.sha,**kwargs)

    def test_preview_stale_no_cloud_or_execution(self):
        with patch("privacy_sandbox.execute_container") as execute:
            p=self.invoke()
            self.assertEqual(p["network"],"none")
            self.assertNotIn("synthetic-fixture",str(p))
            with self.assertRaises(ValueError): self.invoke(expected="wrong")
            execute.assert_not_called()

    def test_offline_runner_only_prompt_and_model_read_only_mount(self):
        p=self.invoke()
        def fake(source,private,image,command,resource,extra):
            self.assertEqual((source/"prompt.txt").read_text(),"DB_PASSWORD=synthetic-fixture")
            self.assertEqual(extra,((self.model,"/models/model.gguf"),))
            self.assertIn("--no-display-prompt",command)
            return {"status":"ok","output":"local"}
        with patch("privacy_sandbox.execute_container",side_effect=fake),patch("privacy_network.send") as send:
            result=self.invoke(expected=p["sha256"])
            self.assertEqual(result["provider"],"local")
            send.assert_not_called()

    def test_modified_model_digest_blocks(self):
        p=self.invoke()
        self.model.write_bytes(b"GGUFdifferent")
        new=self.invoke()
        with patch("privacy_sandbox.execute_container") as execute:
            with self.assertRaises(ValueError): self.invoke(expected=new["sha256"])
            execute.assert_not_called()

    def test_symlink_and_non_gguf_refused(self):
        self.model.write_bytes(b"wrong")
        with self.assertRaises(ValueError): self.invoke()
        other=self.root/"other"
        other.write_bytes(b"GGUFfile")
        self.model.unlink()
        self.model.symlink_to(other)
        with self.assertRaises(ValueError): self.invoke()


    def test_group_writable_model_refused(self):
        self.model.chmod(0o664)
        with self.assertRaises(ValueError):
            self.invoke()
