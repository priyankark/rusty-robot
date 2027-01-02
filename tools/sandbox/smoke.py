"""Exercise the real guest. Use a dedicated test VM/profile with no personal tabs."""
import json
from pathlib import Path
import runpy
import secrets
import subprocess
import sys
import tempfile
import time

CLI = Path(__file__).resolve().parents[2] / "scripts/rr-sandbox"


def rr(*args, data=b"", reject=False):
    proc = subprocess.run([CLI, *map(str, args)], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=70)
    if reject == (proc.returncode == 0):
        raise RuntimeError(f"Unexpected result for {args[0]}: {proc.stderr.decode()}")
    return proc.stdout


def viewer_smoke(folder, see):
    tools = Path(__file__).resolve().parent
    test = folder / "viewer-smoke"
    subprocess.run(["swiftc", "-parse-as-library", "-D", "OFFSCREEN_TEST", tools / "Viewer.swift",
                    tools / "ViewerSmoke.swift", "-o", test], check=True)
    sandbox = runpy.run_path(str(CLI))["Sandbox"](False)
    assert sandbox.viewer_state() == "detached"
    # Use the CLI in a separate process, so the test covers lock inheritance
    # after the launcher exits. Even failed recall attempts stay offscreen.
    def launch(*args, op="open", reject=False):
        entry = """import runpy, sys
binary = sys.argv.pop(1)
controller = runpy.run_path(sys.argv.pop(1))
controller["Sandbox"].build_viewer = lambda self: binary
controller["main"]()"""
        proc = subprocess.run([sys.executable, "-c", entry, test, CLI, op, *args],
                              capture_output=True, timeout=40)
        if reject == (proc.returncode == 0):
            raise RuntimeError("Unexpected viewer launch result: " + proc.stderr.decode())
        return proc.stderr

    launch(op="preview")
    assert json.loads(rr("status"))["viewer"] == "preview"
    rr("key", see("Received Isolated 42"), "enter")
    rr("hide")
    assert json.loads(rr("status"))["viewer"] == "detached"
    # The guest preview endpoint also rejects nonempty input if a client misbehaves.
    try:
        sandbox.desktop("preview", data=b'[{"op":"key","key":"enter"}]\n')
    except subprocess.CalledProcessError:
        pass
    else:
        raise AssertionError("Read-only guest accepted input")
    launch(op="preview")
    old = see("Received Isolated 42")
    launch()
    try:
        assert json.loads(rr("status"))["viewer"] == "attached"
        rr("observe", folder / "private.png", reject=True)
        assert not (folder / "private.png").exists()
        rr("key", old, "enter", reject=True)
        rr("run", "true", reject=True)
        rr("hide", reject=True)
        launch(op="preview", reject=True)
        launch("https://example.org", reject=True)
        launch()
        deadline = time.monotonic() + 5
        raised = sandbox.handoff / "raised"
        while not raised.exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        assert raised.exists()
        raised.unlink()
    finally:
        rr("detach")
    sandbox.wait_for_user(2)
    rr("key", old, "enter", reject=True)
    see("Received Viewer+42@Demo!")
    (sandbox.handoff / "test-close").touch()
    assert b"remains paused" in launch("--wait", reject=True)
    rr("observe", folder / "closed.png", reject=True)
    (sandbox.handoff / "test-done").touch()
    launch("--wait")
    see("Received Viewer+42@Demo!")
    print("PASS: passive preview, automation while watching, hide and exclusive takeover")
    print("PASS: close stays private, Done & Resume releases control")
    print("PASS: offscreen AppKit viewer, private input, exclusive handoff, recall, detach and fresh observation")


def exercise(folder, url, marker):
    head = folder / "head.png"
    rr("headless", url, head)
    assert head.read_bytes().startswith(b"\x89PNG") and head.stat().st_size > 2000
    rr("browser", url)

    def see(title):
        end = time.monotonic() + 12
        while time.monotonic() < end:
            path = folder / (secrets.token_hex(8) + ".png")
            try:
                frame = json.loads(rr("observe", path))
            except RuntimeError as exc:
                if "No active guest window" not in str(exc):
                    raise
                time.sleep(0.2)
                continue
            if frame["window"]["title"].startswith(title):
                assert frame["size"] == [1440, 900]
                return frame["token"]
            time.sleep(0.2)
        raise TimeoutError(f"Did not observe {title!r} in the guest")

    old = see(marker)
    current = see(marker)
    rr("click", old, 320, 295, reject=True)
    rr("click", current, 320, 295)
    rr("click", current, 320, 295, reject=True)
    rr("type", see(marker), data=b"Isolated 42")
    rr("key", see(marker), "enter")
    token = see("Received Isolated 42")
    rr("click", token, -1, 100, reject=True)
    if sys.platform == "darwin":
        viewer_smoke(folder, see)
    print("PASS: headless PNG, guest click, text and Enter, observed form value, stale and invalid clicks")


def main():
    marker = "Test-" + secrets.token_hex(6)
    # Serve only this inline fixture on guest loopback. No filesystem access.
    page = f"""<!doctype html><title>{marker}</title>
<style>body{{background:#eee}}input{{position:fixed;left:60px;top:110px;
width:580px;height:190px;font-size:40px}}</style>
<form onsubmit="document.title='Received '+this.elements[0].value; return false">
<input placeholder="Guest input"></form>"""
    server = """from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type","text/html")
        self.end_headers()
        self.wfile.write(%r)
HTTPServer(("127.0.0.1", 18467),Handler).serve_forever()""" % page.encode()
    unit = "rr-" + marker
    rr("run", "systemd-run", "--user", "--collect", "--unit=" + unit,
       "--property=RuntimeMaxSec=180", "python3", "-c", server)
    try:
        with tempfile.TemporaryDirectory() as d:
            exercise(Path(d), "http://127.0.0.1:18467/" + marker, marker)
    finally:
        rr("run", "systemctl", "--user", "stop", unit)


if __name__ == "__main__":
    main()
