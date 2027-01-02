"""Check the published install paths offline, independently of the working version."""
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
npm = "0.1.4"
cargo = "0.1.4"
release = "0.1.6"
repo = "https://github.com/priyankark/rusty-robot"
archive = f"{repo}/releases/download/v{release}/priyankark-rusty-robot-{release}.tgz"


def check(condition, message):
    if not condition:
        raise SystemExit(message)


for name in ("README.md", "packages/node/README.md", "docs/automation.md", "docs/sandbox.md"):
    page = root / name
    text = page.read_text(encoding="utf-8")
    for link in re.findall(r"\]\(([^\s)]+)\)", text):
        if "://" in link:
            continue
        path, _, fragment = link.partition("#")
        dest = page.parent / path if path else page
        check(dest.exists(), f"{name}: missing {link}")
        if fragment:
            headings = re.findall(r"^#+ (.*)$", dest.read_text(encoding="utf-8"), re.M)
            anchors = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
            check(fragment in anchors, f"{name}: missing heading {link}")
    if name.endswith("README.md"):
        installs = re.findall(r"^npm install (\S+)", text, re.M)
        expected = [f"@priyankark/rusty-robot@{npm}"]
        if name == "packages/node/README.md":
            expected.append(archive)
        check(installs == expected, f"{name}: expected {expected}, saw {installs}")
    if name == "README.md":
        check(f'rusty-robot-desktop = "{cargo}"' in text, "Check Cargo version")
        check(f'git = "{repo}", tag = "v{release}"' in text, "Check Git tag")
        for skill in ("cua", "rusty-robot"):
            check(f"https://skills.sh/priyankark/rusty-robot/{skill}" in text and
                  f"npx skills add priyankark/rusty-robot --skill {skill}" in text and
                  (root / "skills" / skill / "SKILL.md").is_file(), f"Check {skill} install path")
    for stale in ("these apis are unreleased", "unreleased source apis", "capture isolation (unreleased)"):
        check(stale not in text.lower(), f"{name}: stale release guidance")
print("Install versions, skills and local guide links verified")
