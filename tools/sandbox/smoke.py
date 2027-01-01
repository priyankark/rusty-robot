"""Exercise the real guest. Use a dedicated test VM/profile with no personal tabs."""
import json
from pathlib import Path
import secrets
import subprocess
import tempfile
import time

CLI = Path(__file__).resolve().parents[2] / "scripts/rr-sandbox"


def rr(*args, data=b"", reject=False):
    proc = subprocess.run([CLI, *map(str, args)], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=70)
    if reject == (proc.returncode == 0):
        raise RuntimeError(f"Unexpected result for {args[0]}: {proc.stderr.decode()}")
    return proc.stdout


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
