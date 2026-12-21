"""Opt-in real isolation probe on an operator-controlled rootless Docker host."""
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import privacy_sandbox

@unittest.skipUnless(os.environ.get("TOOLKIT_REAL_PRIVACY_DOCKER")=="1",
                     "Real rootless Docker isolation probe not requested")
class RealIsolationTests(unittest.TestCase):
    def test_only_selected_files_readonly_and_no_external_network(self):
        image=os.environ["TOOLKIT_PRIVACY_IMAGE"]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"fixture.txt").write_text("only-selected")
            (root/".env").write_text("synthetic-canary-only")
            program="""import os, socket
assert open('/workspace/fixture.txt').read() == 'only-selected'
assert not os.path.exists('/workspace/.env')
assert not os.path.exists('/var/run/docker.sock')
assert set(os.listdir('/sys/class/net')) <= {'lo'}
for path in ('/workspace/fixture.txt','/toolkit-root-write-test'):
    try:
        with open(path,'w') as f: f.write('fixture')
    except OSError: pass
    else: raise AssertionError('write was allowed')
try:
    with socket.create_connection(('192.0.2.1',443),timeout=1): pass
except OSError: pass
else: raise AssertionError('unexpected network path')
print('isolation-probe-ok')
"""
            cmd=["/usr/bin/python3","-c",program]
            p=privacy_sandbox.run(root,["fixture.txt"],image,cmd)
            result=privacy_sandbox.run(root,["fixture.txt"],image,cmd,expected=p["sha256"])
            self.assertEqual(result["status"],"ok",result)
            self.assertIn("isolation-probe-ok",result["output"])
