import importlib.util
import unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("setup_config",Path(__file__).resolve().parents[1]/"scripts/setup.py")
setup=importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)
class SetupTests(unittest.TestCase):
    def test_acl(self):
        self.assertEqual(setup.networks("192.0.2.8\n2001:db8::/48 # admin"),["192.0.2.8/32","2001:db8::/48"])
    def test_deny_invalid(self):
        for raw in ("","allow all;","0.0.0.0/0","::/0","192.0.2.5;"):
            with self.subTest(raw=raw),self.assertRaises(ValueError): setup.networks(raw)
    def test_render(self):
        ip,port=setup.settings("192.0.2.10",8443)
        s=setup.render(ip,port,setup.networks("192.0.2.8"))
        self.assertIn("allow 192.0.2.8/32;",s)
        self.assertIn("deny all;",s)
        self.assertIn("satisfy all;",s)
        self.assertIn("listen 192.0.2.10:8443 ssl;",s)
