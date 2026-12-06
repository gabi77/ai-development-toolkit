import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import extensions, extension_artifacts as artifacts, catalog, configure

class ExtensionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def write(self,name,data):
        path=self.root/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(data))
        return path
    def sample(self):
        return {"version":"fixture","nodes":[{"id":"file:a.php","name":"Order","type":"file","summary":"private source"},{"id":"class:Payment","name":"Payment","type":"class"}],"edges":[{"source":"file:a.php","target":"class:Payment","type":"depends_on"}]}
    def test_inventory_and_lock(self):
        data=extensions.listing(self.root)
        self.assertEqual(data["total"],25)
        self.assertEqual(sum(v["interest"]==5 for v in data["extensions"].values()),14)
        self.assertEqual(data["extensions"]["understand-anything"]["coverage"],"artifact-bridge")
        self.assertEqual(data["extensions"]["design-extract"]["coverage"],"artifact-bridge")
        with self.assertRaises(ValueError):catalog.lock(self.root,"understand-anything","main",True)
        catalog.lock(self.root,"understand-anything","a"*40,True)
        self.assertFalse(extensions.plan(self.root,"understand-anything")["lock"]["verified"])
        self.assertFalse(extensions.plan(self.root,"context-mode")["automatic_install"])
    def test_graph_import_query_and_stale(self):
        self.write(".ua/knowledge-graph.json",self.sample())
        with patch("subprocess.run") as proc:
            p=artifacts.import_artifact(self.root,"graph",".ua/knowledge-graph.json")
            proc.assert_not_called()
        self.assertFalse(p["applied"])
        self.assertFalse((self.root/artifacts.STATE).exists())
        artifacts.import_artifact(self.root,"graph",".ua/knowledge-graph.json",True)
        status=artifacts.status(self.root)["graph"]
        self.assertEqual(status["summary"]["nodes"],2)
        self.assertNotIn("private source",json.dumps(status))
        q=artifacts.architecture_query(self.root,"order")
        self.assertEqual(q["total_matches"],1)
        self.assertEqual(q["connections"][0]["target"],"class:Payment")
        self.assertNotIn("private source",json.dumps(q))
        data=self.sample();data["nodes"][0]["name"]="OrderV2"
        self.write(".ua/knowledge-graph.json",data)
        self.assertEqual(artifacts.status(self.root)["graph"]["status"],"stale")
        with self.assertRaises(ValueError):artifacts.architecture_query(self.root,"order")
    def test_invalid_graph_and_paths(self):
        data=self.sample();data["edges"][0]["target"]="missing"
        self.write("bad.json",data)
        with self.assertRaises(ValueError):artifacts.import_artifact(self.root,"graph","bad.json",True)
        with self.assertRaises(ValueError):artifacts.import_artifact(self.root,"graph","../bad.json")
        self.write("ok.json",self.sample())
        (self.root/"link.json").symlink_to(self.root/"ok.json")
        with self.assertRaises(ValueError):artifacts.import_artifact(self.root,"graph","link.json")
        self.assertFalse((self.root/artifacts.STATE).exists())
    def test_design_token_diff(self):
        self.write("a.json",{"color":{"$type":"color","primary":{"$value":"#ffffff"},"old":{"$value":"#000000"}},"size":{"$value":12,"$type":"dimension"}})
        self.write("b.json",{"color":{"$type":"color","primary":{"$value":"#eeeeee"},"new":{"$value":"#111111"}},"size":{"$value":12,"$type":"dimension"}})
        r=artifacts.design_diff(self.root,"a.json","b.json")
        self.assertEqual((r["added"],r["removed"],r["changed"],r["unchanged"]),(1,1,1,1))
        artifacts.import_artifact(self.root,"design-tokens","a.json",True)
        self.assertEqual(artifacts.status(self.root)["design-tokens"]["summary"]["types"],{"color":2,"dimension":1})
        self.assertNotIn("#ffffff",json.dumps(artifacts.status(self.root)))
        self.write("flat.json",{"primary":"#fff"})
        with self.assertRaises(ValueError):artifacts.import_artifact(self.root,"design-tokens","flat.json")
    def test_design_mcp_preview_only(self):
        binary=self.root/"designlang"
        binary.write_text("#!/bin/sh\nexit 99\n");binary.chmod(0o755)
        with patch("subprocess.run") as proc:
            result=configure.mcp(self.root,"claude","design-extract","1.2.3",False,str(binary))
            proc.assert_not_called()
        self.assertEqual(result["configuration"]["mcpServers"]["designlang"]["args"],["mcp"])
        self.assertFalse(result["version_verified"])
        self.assertFalse((self.root/".mcp.json").exists())
        self.assertIn("[mcp_servers.designlang]",configure.mcp(self.root,"codex","design-extract","1.2.3",False,str(binary))["snippet"])
        with self.assertRaises(ValueError):configure.mcp(self.root,"claude","design-extract","1.2.3",True,str(binary))
    def test_json_duplicate_keys_and_large_input(self):
        (self.root/"dup.json").write_text('{"nodes":[],"nodes":[],"edges":[]}')
        with self.assertRaises(ValueError):artifacts.read(self.root,"dup.json")
        with patch.object(artifacts,"MAX_BYTES",10):
            with self.assertRaises(ValueError):artifacts.read(self.root,"dup.json")
