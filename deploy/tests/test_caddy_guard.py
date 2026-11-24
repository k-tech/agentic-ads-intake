import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

spec = importlib.util.spec_from_file_location("caddy_guard", Path(__file__).parents[1] / "caddy_guard.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def config():
    return {"apps": {"http": {"servers": {"shared": {
        "listen": [":443"], "routes": [
            {"match": [{"host": [host]}], "handle": [{
                "handler": "reverse_proxy", "upstreams": [{"dial": port}],
            }]} for host, port in module.REQUIRED.items()
        ],
    }}}}}


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.guard = module.Guard(root / "etc", root / "state")
        self.files = {"Caddyfile": "import sites.d/*.caddy\n", "sites.d/ads.caddy": "good config\n"}
        self.good = {"files": self.files, "config": config()}
        for name, text in self.files.items():
            module.atomic_write(self.guard.config_dir / name, text)
        module.atomic_write(self.guard.good, json.dumps(self.good))

    def test_actual_incident_shape_missing_other_site_is_rejected(self):
        current = config()
        module.check_routes(current)
        current["apps"]["http"]["servers"]["shared"]["routes"] = current["apps"]["http"]["servers"]["shared"]["routes"][1:]
        with self.assertRaisesRegex(module.Rejected, "agentic-ads"):
            module.check_routes(current)

    def test_hostname_alone_with_wrong_port_is_rejected(self):
        current = config()
        current["apps"]["http"]["servers"]["shared"]["routes"][0]["handle"][0]["upstreams"][0]["dial"] = "127.0.0.1:9999"
        with self.assertRaises(module.Rejected):
            module.check_routes(current)

    def test_http_only_and_disabled_certificate_management_are_rejected(self):
        for change in [{"listen": [":80"]}, {"automatic_https": {"disable_certificates": True}}]:
            with self.subTest(change=change):
                current = config()
                current["apps"]["http"]["servers"]["shared"].update(change)
                with self.assertRaises(module.Rejected):
                    module.check_routes(current)

    def test_rejected_reload_recovers_disk_and_live_without_approving_bad_config(self):
        module.atomic_write(self.guard.config_dir / "Caddyfile", "tally only\n")
        self.guard.candidate = Mock(side_effect=[module.Rejected("missing ads"), self.good])
        self.guard.apply = Mock()
        self.assertEqual(self.guard.run("reload"), 1)
        self.assertEqual(self.guard.files(), self.files)
        self.guard.apply.assert_called_once_with(self.good)
        self.assertEqual(json.loads(self.guard.good.read_text()), self.good)
        self.assertEqual(len(list(self.guard.state_dir.glob("rejected-*.json"))), 1)

    def test_watcher_recovers_removed_site_and_preserves_new_rejected_file(self):
        (self.guard.config_dir / "sites.d/ads.caddy").unlink()
        module.atomic_write(self.guard.config_dir / "sites.d/bad.caddy", "invalid new config\n")
        self.guard.candidate = Mock(side_effect=[module.Rejected("missing ads"), self.good])
        self.guard.apply = Mock()
        self.assertEqual(self.guard.run("watch"), 0)
        self.assertEqual(self.guard.files(), self.files)
        self.assertEqual(len(list((self.guard.config_dir / "sites.d").glob("bad.caddy.rejected-*"))), 1)
        self.guard.apply.assert_called_once_with(self.good)

    def test_watching_valid_unapplied_edit_does_not_approve_it(self):
        candidate = copy.deepcopy(self.good)
        candidate["files"]["sites.d/ads.caddy"] = "new config\n"
        self.guard.candidate = Mock(return_value=candidate)
        self.guard.apply = Mock()
        self.assertEqual(self.guard.run("watch"), 0)
        self.guard.apply.assert_not_called()
        self.assertEqual(json.loads(self.guard.good.read_text()), self.good)

    def test_failed_live_reload_restores_previous_successful_snapshot(self):
        candidate = copy.deepcopy(self.good)
        candidate["files"]["Caddyfile"] += "# changed\n"
        self.guard.candidate = Mock(return_value=candidate)
        self.guard.apply = Mock(side_effect=[module.Rejected("reload failed"), None])
        self.assertEqual(self.guard.run("reload"), 1)
        self.assertEqual(self.guard.files(), self.files)
        self.assertEqual(json.loads(self.guard.good.read_text()), self.good)


if __name__ == "__main__":
    unittest.main()
