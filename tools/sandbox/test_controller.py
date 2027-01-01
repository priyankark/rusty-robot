"""Controller contracts. No VM, live input, network or screen permissions needed."""
from pathlib import Path
import json
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

module = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/rr-sandbox"))
Sandbox = module["Sandbox"]
parse = module["parse"]
running = {"status": "Running"}


class Controller(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.guest = Sandbox(False)
        self.guest.state = Path(d.name) / "session.frame"
        self.token = "current"
        self.action = parse(["key", self.token, "enter"])
        self.issue()

    def issue(self, when=100):
        self.guest.state.write_text(json.dumps({"token": self.token, "frame": {}, "time": when}))

    def test_no_guest_no_action(self):
        with patch.object(self.guest, "desktop") as desktop:
            for state in (None, {"status": "Stopped"}, {"status": "Broken"}):
                with patch.object(self.guest, "info", return_value=state), self.assertRaises(RuntimeError):
                    self.guest.dispatch(self.action)
            desktop.assert_not_called()

    def test_config_rejects_sharing_and_wrong_os(self):
        check = module["check_config"]
        base = dict(os="Linux", plain=True, ssh={})
        check({"config": base}, False)
        for change in [dict(os="Darwin"), dict(plain=False), dict(mounts=["/home"]),
                       dict(portForwards=[{}]), dict(propagateProxyEnv=True),
                       dict(ssh={"forwardAgent": True}), dict(ssh={"forwardX11": True}),
                       dict(ssh={"loadDotSSHPubKeys": True}), dict(additionalDisks=["work"])]:
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                check({"config": dict(base, **change)}, False)

    def test_no_stale_input_or_replay_after_timeout(self):
        with patch("time.time", return_value=110), patch.object(self.guest, "request") as send:
            with self.assertRaises(RuntimeError):
                self.guest.act(parse(["key", "old", "a"]))
            for when in (-15, 111):
                self.issue(when)
                with self.assertRaises(RuntimeError):
                    self.guest.act(self.action)
            send.assert_not_called()
            self.issue()
            send.side_effect = subprocess.TimeoutExpired("limactl", 60)
            with self.assertRaises(subprocess.TimeoutExpired):
                self.guest.act(self.action)
            with self.assertRaises(RuntimeError):
                self.guest.act(self.action)
            send.assert_called_once()

    def test_invalid_image_or_existing_path_issues_no_token(self):
        output = self.guest.state.with_suffix(".png")
        output.write_bytes(b"keep")
        with patch.object(self.guest, "info", return_value=running), patch.object(self.guest, "request") as req:
            req.return_value = b'{}\ntruncated'
            with self.assertRaises(RuntimeError):
                self.guest.dispatch(parse(["observe", str(output)]))
            req.return_value = b'{}\n' + module["PNG"] + b'IEND\xaeB\x60\x82'
            with self.assertRaises(FileExistsError):
                self.guest.dispatch(parse(["observe", str(output)]))
            self.assertFalse(self.guest.state.exists())
            self.assertEqual(output.read_bytes(), b"keep")

    def test_argv_stays_in_guest(self):
        arg = "https://example.org/?x=$(false)&y=42"
        with patch.object(self.guest, "info", return_value=running), patch("subprocess.run") as proc:
            self.guest.dispatch(parse(["browser", arg]))
            cmd = proc.call_args.args[0]
            self.assertEqual(cmd[0], "limactl")
            self.assertIn("--preserve-env=false", cmd)
            self.assertEqual(cmd[-1], arg)
            self.assertNotIn(arg, " ".join(cmd[:-1]))
            self.assertNotIn("DISPLAY", proc.call_args.kwargs["env"])
            self.assertFalse(self.guest.state.exists())

    def test_reject_local_files_credentials_and_flags(self):
        for url in ["file:///etc/passwd", "https://id:pass@example.org", "--no-sandbox",
                    "javascript:alert()", "https://x/\n"]:
            with self.assertRaises(module["argparse"].ArgumentTypeError):
                module["url"](url)


if __name__ == "__main__":
    unittest.main()
