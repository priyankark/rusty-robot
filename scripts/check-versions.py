"""Run on Linux CI with Python 3.11+ before packaging or tagging."""
import json
import os
from pathlib import Path
import tomllib

root = Path(__file__).resolve().parents[1]
versions = {}
for path in ("Cargo.toml", "crates/rusty-robot-node/Cargo.toml", "crates/rusty-robot-media/Cargo.toml"):
    versions[path] = tomllib.loads((root / path).read_text())["package"]["version"]
versions["packages/node/package.json"] = json.loads((root / "packages/node/package.json").read_text())["version"]
if len(set(versions.values())) != 1:
    raise SystemExit(f"Package version mismatch: {versions}")
if "RELEASE_TAG" in os.environ and os.environ["RELEASE_TAG"] != "v" + versions["Cargo.toml"]:
    raise SystemExit("Release tag must match the Cargo and Node package versions")
print("All packages agree on", versions["Cargo.toml"])
