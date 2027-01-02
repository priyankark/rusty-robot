# A private desktop for Rusty Robot

Run the target and the Rust driver in a dedicated guest while continuing to use
the host keyboard and mouse. The standard library API still targets the desktop
of its calling process. This optional launcher lives in the source checkout.

## Quick start on Apple silicon

Use the current `main` checkout for the latest handoff fixes. The launcher
requires a macOS or Linux host with Lima 2.x. On Windows, use the native API.
On Apple silicon, install Homebrew, Python 3.9+, Rust 1.88+ with rustup and
Xcode Command Line Tools. Skip the first two commands if already in the checkout.

```sh
git clone https://github.com/priyankark/rusty-robot.git
cd rusty-robot
brew install lima
rustup target add aarch64-unknown-linux-musl
mkdir -p "$HOME/.local/bin"
ln -s "$PWD/scripts/rr-sandbox" "$HOME/.local/bin/rr-sandbox"
export PATH="$HOME/.local/bin:$PATH"
rr-sandbox up
rr-sandbox headless https://example.org preview.png
rr-sandbox browser https://example.org
rr-sandbox observe step-01.png
```

The export applies to this shell. For future terminals, add that export to
your shell profile. Make sure the agent can find `rr-sandbox` on its PATH.

Use the token from `observe` once, for example `rr-sandbox key "$token" l control`.
Observation waits up to eight seconds for an active guest window. Check that
the page has finished loading and inspect each frame before deciding on input. See the
[agent reference](../skills/rusty-robot/references/sandbox.md) for clicks, scroll,
typing, verification and recovery. When finished, run `rr-sandbox stop`.

The default guest uses 2 vCPUs, 3 GiB of RAM and a 14 GiB sparse disk. The first
launch downloads the Lima Debian 13 template and installs packages in the guest.
Subsequent starts reuse it. On x86_64 hosts with Lima virtualization available,
use the x86_64-unknown-linux-musl Rust target instead. The launcher cross-compiles
the Rust guest from this checkout with rust-lld. No Rust toolchain is needed in
the guest. A macOS host needs no Accessibility or Screen Recording grants for
this workflow.

## Choose how to work

| Mode | Interaction |
| --- | --- |
| Sandbox (headless) | Default. The guest runs out of sight. `browser` keeps the guest session. `headless` takes one fresh, stateless screenshot. |
| Sandbox (preview) | Watch the agent on a Mac without sharing control. The viewer displays the Linux desktop and accepts no guest input. |
| No sandbox | Use the Rusty Robot native API directly on the live desktop. This shares the user's mouse and keyboard and requires permission for that target. |

```sh
rr-sandbox preview https://example.org
rr-sandbox status
rr-sandbox observe watching.png
rr-sandbox hide
```

Omit the URL to watch an existing task. A ring marks the guest pointer only
in preview. The preview opens without asking macOS
for keyboard focus. Closing it or clicking **Hide Preview** leaves the guest
and automation running. `open` closes preview before handing control to a person.
Use `preview` after release to watch again. Preview and handoff require Xcode
Command Line Tools on the Mac host. Use `status` to distinguish `preview`,
`attached` (private handoff), `paused`, and `detached` (no viewer).

The agent skill selects a mode from the request and asks when the choice
changes what's possible. The launcher always targets a guest and has no live
fallback. Never disable Chromium's own sandbox to select a desktop.

When another command owns the launcher, `status` reports `viewer: busy`.
Wait for it to finish and check again before acting.

## Bring the guest forward for sign-in

The viewer supports ordinary clicks and typing. Dragging, right-click and
input-method composition are unavailable, so some challenges may require
another sign-in method.

On a Mac with Xcode Command Line Tools, the launcher compiles a small AppKit
viewer on first use. It can start the default Linux guest for you.

```sh
rr-sandbox open https://web.whatsapp.com/
# Or, to take over the current guest tab and wait for the user
rr-sandbox open --wait
rr-sandbox status
rr-sandbox detach
```

Click inside the guest to enable typing. Check the address bar before entering
credentials or scanning a QR code. The viewer supports clicks, scrolling, text,
navigation keys and common browser shortcuts. It has no host clipboard bridge.
The viewer exchanges input and frames directly over pipes to Lima without a
listening port. It does not save frames or keystrokes. The guest browser can
retain history, cookies and signed-in accounts.

**Done & Resume** closes the window and releases control after pending input is
acknowledged. Hide any sensitive fields before resuming. The user can also run
`rr-sandbox detach` to release control without shutting down the guest. Closing
with the red button, quitting or losing the viewer keeps automation paused.
Run `rr-sandbox open` without a URL to repair the guest display and reopen
or raise the viewer. After an unexpected shutdown, the original tab may be gone.
The viewer never repeatedly takes back focus if you switch apps.

While status reports `attached` or `paused`, the launcher blocks capture, input,
guest commands and shutdown. The optional `--wait` returns on release, or exits
with an error on close or after 15 minutes without forcing release. Once status
shows `detached`, take a new observation. All earlier input tokens are invalid.
The agent decides when a task needs a human. The launcher does not inspect pages
to detect logins. The pause coordinates cooperating clients of this launcher.
Other software with access to the same macOS account can bypass it.

## What stays isolated

The Linux guest uses a private Xvfb display at 1440 × 900, an X authority cookie,
Openbox and Chromium. The host sends commands over Lima's SSH connection. It
does not load the desktop library or dispatch native events. The launcher uses
a separate Lima home at `~/.local/share/rusty-robot/lima`, plain mode, no shared
folders, no host X11 or agent forwarding, and no automatic port forwarding.
Closing a terminal leaves the desktop running. Stopping the VM preserves the
browser profile and guest files, including any signed-in sessions. Keep the
profile for one trusted operator. Other processes with access to the same host
account may also control the VM.

This isolates user interaction. The guest has network access and its user has
guest sudo. Use trusted workloads. The launcher serializes its own commands,
but cannot exclude applications or independent SSH clients in the guest.
A changed boot, active window, title, geometry or display invalidates input.
An unchanged title cannot prove which tab or field is focused. A long type
operation may partially complete if focus changes. Automated typing stops
between characters after 45 seconds. Check the field before retrying.

Use `rr-sandbox run PROGRAM [ARG ...]` to run an existing trusted consumer in
the VM with the same display. On Linux, the guest sends SIGTERM to the command
after 275 seconds and SIGKILL five seconds later. The host waits up to 300
seconds. Detached processes can survive these limits. A timeout
does not confirm that the guest command stopped. To supply a file, pipe its contents explicitly.

```sh
rr-sandbox run --stdin sh -c 'cat > example.txt' < example.txt
rr-sandbox run cat example.txt
```

Shell metacharacters are literal unless you explicitly invoke a guest shell.
No host working directory or login state is mapped into the VM. Output files
are created exclusively. Use unique paths and keep sensitive images private.

## Optional native macOS guest (experimental)

For Safari or AppKit, use a separately prepared Apple silicon macOS VM. This
route requires a GUI login and guest permissions. It has not been verified in
the Linux smoke test. Creating a macOS VM downloads a large restore image and
may show an installer. Do this separately from unattended work.

Use the same dedicated Lima home and name `rr-macos`. For example, with Lima
2.3 and Apple's virtualization driver:

```sh
export LIMA_HOME="$HOME/.local/share/rusty-robot/lima"
limactl create -y --name=rr-macos --plain --mount-none \
  --set='.ssh.forwardAgent = false | .ssh.loadDotSSHPubKeys = false | .propagateProxyEnv = false' template:macos
limactl start rr-macos
```

Complete setup in the guest, sign in to its desktop as the guest SSH user and
leave that session unlocked. Run `rr-sandbox --macos up` to install the native
driver at `~/.rr-guest` in that VM. Authorize the responsible guest process for
Accessibility and Screen Recording in guest settings. Use `--macos` before each
command, including `browser`, `observe` and `stop`. Apple VM model checks and
permission preflights fail closed. The launcher never starts a macOS VM on its
own. If the guest session cannot access the GUI, stop and resolve it there.
Use Linux for the headless renderer.

## Verification

`python3 tools/sandbox/test_controller.py` runs offline tests. To verify native
delivery on a dedicated Linux guest, run `rr-sandbox up` followed by
`python3 tools/sandbox/smoke.py`. This opens a guest-only loopback page, tests
a fresh headless render, clicks a text box, types and submits the form, verifies
the received value in the browser title and rejects replay and invalid inputs.
On macOS it also runs the AppKit viewer offscreen against this form and checks
exclusive access, recall, close, detach and explicit resume. It leaves the
result tab open for inspection. No external form receives data.
