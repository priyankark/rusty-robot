"""Controller contracts. No VM, live input, network or screen permissions needed."""
from pathlib import Path
import fcntl
import json
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import call, patch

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
        self.guest.handoff = Path(d.name) / "handoff"
        self.token = "current"
        self.action = parse(["key", self.token, "enter"])
        self.issue()

    def issue(self, when=100):
        self.guest.state.write_text(json.dumps({"token": self.token, "frame": {}, "time": when}))

    def test_handoff_blocks_input_capture_and_alternate_paths(self):
        folder = self.guest.handoff
        folder.mkdir()
        (folder / "paused").touch()
        with patch.object(self.guest, "info", return_value=running), patch.object(self.guest, "lima") as lima:
            with (folder / "owner").open("a") as owner:
                fcntl.flock(owner, fcntl.LOCK_EX)
                self.assertEqual(self.guest.viewer_state(), "attached")
                for args in (["observe", "blocked.png"], ["run", "true"], ["headless", "about:blank", "x"],
                             ["key", "current", "enter"], ["up"], ["stop"], ["browser", "about:blank"],
                             ["open", "about:blank"], ["preview"], ["hide"]):
                    with self.subTest(args=args), self.assertRaises(RuntimeError):
                        self.guest.dispatch(parse(args))
                self.guest.dispatch(parse(["open"]))
                self.assertTrue((folder / "front").exists())
                with self.assertRaisesRegex(RuntimeError, "Still waiting"):
                    self.guest.wait_for_user(0)
            # A crash releases the kernel lock but leaves the privacy marker.
            self.assertEqual(self.guest.viewer_state(), "paused")
            with self.assertRaisesRegex(RuntimeError, "remains paused"):
                self.guest.wait_for_user(1)
            with self.assertRaises(RuntimeError):
                self.guest.dispatch(self.action)
            lima.assert_not_called()

    def test_open_invalidates_frames_and_requires_explicit_resume(self):
        def launch(_, *, preview):
            self.assertFalse(preview)
            self.guest.handoff.mkdir()
            (self.guest.handoff / "paused").touch()
            raise RuntimeError("disconnected")

        with patch.object(self.guest, "info", return_value=running), patch.object(self.guest, "up"), \
                patch.object(self.guest, "desktop") as desktop, patch.object(self.guest, "build_viewer"), \
                patch.object(self.guest, "launch_viewer", side_effect=launch):
            with self.assertRaisesRegex(RuntimeError, "disconnected"):
                self.guest.dispatch(parse(["open", "--wait", "https://example.org/"]))
            desktop.assert_called_once_with("browser", "https://example.org/")
            self.assertFalse(self.guest.state.exists())
            self.assertEqual(self.guest.viewer_state(), "paused")
            with patch("builtins.print"):
                self.guest.dispatch(parse(["detach"]))
                self.guest.wait_for_user(1)
            self.assertEqual(self.guest.viewer_state(), "detached")
            with self.assertRaisesRegex(RuntimeError, "Observe"):
                self.guest.dispatch(self.action)

    def test_preview_allows_automation_and_hides_before_handoff(self):
        with patch.object(self.guest, "info", return_value=running), patch.object(self.guest, "up"), \
                patch.object(self.guest, "desktop", return_value=b"window id # 0x1") as desktop, \
                patch.object(self.guest, "build_viewer", return_value="app"), \
                patch.object(self.guest, "launch_viewer") as launch, patch("builtins.print"):
            self.guest.dispatch(parse(["browser", "about:blank"]))
            launch.assert_not_called()
            self.guest.dispatch(parse(["preview"]))
            launch.assert_called_once_with("app", preview=True)
            self.guest.handoff.mkdir()
            (self.guest.handoff / "preview").touch()
            with (self.guest.handoff / "owner").open("a") as owner:
                fcntl.flock(owner, fcntl.LOCK_EX)
                self.assertEqual(self.guest.viewer_state(), "preview")
                self.guest.dispatch(parse(["browser", "about:blank"]))
                desktop.assert_called_with("browser", "about:blank")
                with patch.object(self.guest, "detach", side_effect=RuntimeError("Busy")) as hide:
                    with self.assertRaisesRegex(RuntimeError, "Busy"):
                        self.guest.dispatch(parse(["open"]))
                    hide.assert_called_once_with(preview_only=True)
                    self.assertEqual(launch.call_count, 1)
            self.assertEqual(self.guest.viewer_state(), "detached")
            (self.guest.handoff / "paused").touch()
            for cmd in ["hide", "preview"]:
                with self.assertRaises(RuntimeError):
                    self.guest.dispatch(parse([cmd]))
                self.assertEqual(self.guest.viewer_state(), "paused")

    def test_viewer_rejects_unsupported_guest_before_launch(self):
        self.guest.mac = True
        with patch.object(self.guest, "up") as up, self.assertRaisesRegex(RuntimeError, "Linux sandbox"):
            self.guest.open_viewer(None, None)
        up.assert_not_called()

    def test_paused_reopen_repairs_guest_without_releasing_ownership(self):
        self.guest.handoff.mkdir()
        (self.guest.handoff / "paused").touch()
        with patch.object(self.guest, "up") as up, patch.object(self.guest, "build_viewer"), \
                patch.object(self.guest, "desktop", return_value=b"window id # 0x5") as desktop, \
                patch.object(self.guest, "launch_viewer") as launch, patch("builtins.print"):
            self.guest.open_viewer(running, None)
            up.assert_called_once_with(running)
            desktop.assert_called_once_with("run", "xprop", "-root", "_NET_ACTIVE_WINDOW")
            launch.assert_called_once()
            self.assertEqual(self.guest.viewer_state(), "paused")

    def test_paused_reopen_without_a_window_stays_private(self):
        self.guest.handoff.mkdir()
        (self.guest.handoff / "paused").touch()
        with patch.object(self.guest, "up"), patch.object(self.guest, "build_viewer"), \
                patch.object(self.guest, "desktop", return_value=b"window id # 0x0") as desktop, \
                patch.object(self.guest, "launch_viewer") as launch, patch("builtins.print"):
            self.guest.open_viewer(running, None)
            self.assertEqual(desktop.call_args_list, [
                call("run", "xprop", "-root", "_NET_ACTIVE_WINDOW"),
                call("browser", "about:blank"),
            ])
            launch.assert_called_once()
            self.assertEqual(self.guest.viewer_state(), "paused")

    def test_status_during_provisioning_does_not_query_or_unlock_guest(self):
        folder = self.guest.state.parent
        with (folder / (self.guest.name + ".lock")).open("a") as lock, \
                patch.dict(module["main"].__globals__, HOME=folder), \
                patch("sys.argv", ["rr-sandbox", "status"]), patch("os.umask"), \
                patch.object(Sandbox, "info") as info, patch("builtins.print") as output:
            fcntl.flock(lock, fcntl.LOCK_EX)
            module["main"]()
            self.assertEqual(json.loads(output.call_args.args[0])["viewer"], "busy")
            info.assert_not_called()

    def test_unconfirmed_detach_clears_request(self):
        self.guest.handoff.mkdir()
        with (self.guest.handoff / "owner").open("a") as owner, \
                patch("time.monotonic", side_effect=[0, 21]), patch.object(self.guest, "info") as info:
            fcntl.flock(owner, fcntl.LOCK_EX)
            with self.assertRaisesRegex(RuntimeError, "Release not confirmed"):
                self.guest.dispatch(parse(["detach"]))
            self.assertFalse((self.guest.handoff / "detach").exists())
            info.assert_not_called()

    def test_stopped_guest_and_failed_program(self):
        with patch.object(self.guest, "info", return_value={"status": "Stopped"}), \
                patch.object(self.guest, "lima") as lima:
            self.guest.dispatch(parse(["stop"]))
            lima.assert_not_called()
        failure = subprocess.CalledProcessError(17, ["limactl"])
        with patch.object(self.guest, "info", return_value=running), \
                patch.object(self.guest, "desktop", side_effect=failure), self.assertRaises(SystemExit) as exit:
            self.guest.dispatch(parse(["run", "false"]))
        self.assertEqual(exit.exception.code, 17)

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
