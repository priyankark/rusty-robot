# Validation record

## 0.1.6 release preparation — 2027-01-01

The code going into this patch passed [Rust contracts](https://github.com/priyankark/rusty-robot/actions/runs/53235783735)
and [native desktop validation](https://github.com/priyankark/rusty-robot/actions/runs/53235783699)
at `8ccc9c7`. The hosted macOS test checked focus changes between two applications.
[PR #62](https://github.com/priyankark/rusty-robot/pull/62) also passed the seven-target Node build and install checks.
The local sandbox tests used Debian on Apple silicon. They did not exercise
the optional macOS guest or automate the host desktop.

## Release and registry checks — 2027-01-01

The follow-up switches the Apple silicon package build and install checks to
`macos-26` after GitHub [could not allocate a macOS 15 runner](https://github.com/priyankark/rusty-robot/actions/runs/53228298138/job/164835074249).
The deployment target remains macOS 14. Intel checks still use macOS 15.

- Both archives from [GitHub v0.1.5](https://github.com/priyankark/rusty-robot/releases/tag/v0.1.5) matched the published SHA-256 checksums. The Node archive included seven native binaries. Both it and npm 0.1.4 loaded on macOS arm64 and returned the permission status.
- An external Cargo application using crates.io 0.1.4 passed 66 checks with PNG enabled and 55 without. Both configurations skipped 37 desktop tests.
- [Linux and Windows desktop CI](https://github.com/priyankark/rusty-robot/actions/runs/53228298342) passed on the follow-up branch with Electron 45.8.3. The macOS host desktop was excluded from this run.

## 0.1.5 sandbox release candidate — 2027-01-01

On an Apple silicon Mac, a new Debian 13 Lima VM with an empty Chromium profile
ran the loopback form test. The first run appended text after a click and
Select All. The viewer now waits for the guest's click response before sending
queued typing. Three consecutive cold starts passed with this change. Tests
covered the entered value, stale tokens, exclusive handoff, viewer recall,
close without release, explicit resume, detach and fresh observation. The AppKit
test window ran offscreen. The separate macOS guest backend remains untested.

The preview test exercised guest automation while watching, rejection of
preview input, hiding the viewer and switching to private control.

Local checks passed for the ten controller tests, Swift compilation, Rust
workspace, minimal and media configurations, Rust 1.88 library checks, Clippy,
rustfmt, rustdoc, the Node tests excluding live desktop capture, the reference
audit and benchmark reports. Native host input tests and other operating
systems were outside this local run.

## 0.1.3 capture release — 2026-10-28

The released capture code was merged in `a64a234`. Its [Rust contracts](https://github.com/priyankark/rusty-robot/actions/runs/40749976986)
and [native desktop validation](https://github.com/priyankark/rusty-robot/actions/runs/40749977177)
passed after merge. The preceding PR passed all seven native binary builds and
minimum/current Node installation checks. The release preparation passed local
workspace tests, the packaged-crate publish dry run, and benchmark evidence checks.

See [benchmark.md](../benchmark.md) for the six-round macOS performance experiment,
115-capture quality verification, and hardware/quality limitations. This release
changes capture on macOS 15.2+ and retains the macOS 14 fallback. Hardware coverage
must not be inferred from cross-platform compilation alone. Registry-consumer
checks are run separately after the new version becomes available.


## Registry publication follow-up — 2026-10-27, evening

`@priyankark/rusty-robot@0.1.2` and `agentum@2.2.0` are now public on npm,
with their `latest` tags set to those versions. Fresh registry installations
with install scripts disabled passed native PNG/JPEG processing, invalid-image
rejection, and a real Agentum terminal command through output, exit and cleanup.
The CLI reports 2.2.0. Registry integrity hashes match the tested release archives.
[Agentum 2.2.0 on GitHub](https://github.com/priyankark/agentum-cli/releases/tag/v2.2.0)
is published; its downloaded archive is byte-identical to the six-platform CI artifact.
These results resolve the npm publication gaps recorded in the afternoon below.

AirCodum 0.5.0 remains in [PR #33](https://github.com/priyankark/AirCodum/pull/33),
with all checks passing and automatic merge enabled after its required independent
approval. The running phone server was preserved; loading the new Codex response
parser still requires its restart. The desktop focus and concurrent macOS capture
limitations below remain unresolved by publication.

## New-user dogfood — 2026-10-27, afternoon

Tested on macOS 27 / Apple Silicon with an active 1920×1080 desktop, granted
Accessibility and Screen Recording, Node 24.22.0 and VS Code 1.141.0.
The running phone server was preserved. Raw local evidence is under
`target/dogfood-2026-10-27`; screenshots and credentials are not published.

| User path | Result |
| --- | --- |
| Fresh Cargo application using crates.io 0.1.2 | 65 public API contracts with PNG and 55 without passed; source verified as the registry, not the checkout |
| Published Cargo library driving actual applications | Chromium's eight workflows and native AppKit typing/editing passed using the external application |
| Checkout desktop validation | 34 desktop contracts plus primary, negative-origin secondary, and AppKit workflows passed: 37 executions, no skipped desktop tests |
| Native Node release archive | Fresh public GitHub URL installation with install scripts disabled; native JPEG/PNG processing passed. Local archive integrity-corruption rejection also passed |
| Agentum public npm 2.1.0 | Fresh normal install, version/help, rejected anonymous connection, real authenticated terminal command/output/exit, and independently decoded pairing QR passed |
| Agentum 2.2.0 candidate | 54 tests passed, two existing opt-in tests skipped; actual authenticated AppKit click, Unicode, multiline, shortcut cleanup and drag selection passed |
| AirCodum 0.5.0 candidate VSIX | Seven binary hashes and native media validated; actual isolated VS Code activation, pairing, capture, PNG screenshot command, native editor input, file upload, reconnect and server restart passed |
| Benchmark evidence | 21 Rust/RobotJS comparisons, 13 optimization comparisons and 1,428 batches checked; consumer report regenerated in check mode without differences |

Dogfood reproduced and fixed fractional/non-numeric video quality settings that
could poison the Rust capture loop in both consumers. Regression tests failed
before the fixes and passed afterwards. AirCodum also showed an API-key error
after a successful ordinary file upload; AI is optional, so that error was
removed and a saved-file regression added. AirCodum's suite now has 35 passes, including display-loss recovery.
The Node quickstart was made runnable as a CommonJS file, and the skill now
documents installation from the public archive when npm is unavailable.

The initial clean installs found that `@priyankark/rusty-robot@0.1.2` on npm
returned 404. Both consumers now pin the public GitHub release archive and its
integrity hash in their lockfiles, retaining the same import name. Fresh `npm ci`
installs and full consumer suites pass without a local Rust toolchain or npm
scope publication. The npm mirror still requires account authentication.
Agentum's public npm release is 2.1.0 and Marketplace's AirCodum release is 0.4.0;
the Rust-default 2.2.0/0.5.0 candidates have not yet been published.

Concurrent macOS capture is a separate limitation: a second Node process using
the same executable path timed out while the existing phone server was running.
Both old and new native addons reproduced it. macOS replayd logs showed the two
processes repeatedly replacing each other's connection. The same public addon
captured successfully with an isolated copy of the Node executable, without
stopping the existing server. Under that explicitly isolated condition Agentum
delivered 214 changing, decodable 1440×810 JPEG frames in ten seconds (21.4 FPS,
quality 85, target 30 FPS). This is a single smoke run, not a replacement for the
published repeated A/B benchmark and not a fix for concurrent instances.

This session did not test a physical phone, WAN transport, optional paid AI
services, or physical monitor hot-plug. Published Cargo 0.1.2 consumer tests
[passed on macOS, Windows and Linux](https://github.com/priyankark/rusty-robot/actions/runs/40578986922).
The [native package matrix](https://github.com/priyankark/rusty-robot/actions/runs/40578986881)
passed for all seven binaries on minimum/current Node versions. These hosted
checks establish installation and processing behavior; they do not substitute
for physical desktop validation on every platform.

The final desktop rerun exposed an unavailable main display. Waking the display
restored enumeration; eager display queries had also broken ordinary AirCodum
connections. Both consumers now defer capture lookup into the retryable loop.
AirCodum heartbeat and quality configuration remain usable without a display.
Agentum rejects a stream start without retaining a subscription, and accepts a
retry after the display returns. Regression tests reproduce both failures before
the fixes and pass afterwards.

The updated local VSIX passed video delivery and the independently decoded PNG
screenshot, but repeated input runs stopped at the owned-editor focus guard.
They are **incomplete**, not desktop passes; no focus guard was bypassed. The
previous full journey passed before the display-recovery changes. The exact
CI-built updated VSIX additionally passed all seven binary hashes, native media,
and activation in VS Code 1.101.0 / Node 22.15.1 on the local Mac. The final
[AirCodum matrix](https://github.com/priyankark/AirCodum/actions/runs/40581071719)
passed on macOS ARM64/x64, Linux ARM64/x64 and Windows ARM64/x64, using that
single VSIX and minimum supported VS Code.

The final [Agentum package matrix](https://github.com/priyankark/agentum-cli/actions/runs/40580990823)
also passed on all six targets, on minimum and current Node. Each host installed
the same archive with install scripts disabled, exercised Rust image processing,
and ran a real terminal command through the shipped session manager, checking
output, exit and natural Node shutdown. The Windows check initially bypassed
Agentum's existing PTY cleanup by constructing node-pty directly; the corrected
check uses the product path and passes without forced process exit. The exact
CI archive also passed a fresh installation and terminal run on the local Mac.

The follow-up Codex chat report was reproduced against codex-cli 0.163.0: its
`item.completed` assistant events were ignored by Agentum's legacy parser. The
fix supports current and legacy events, deduplicates completed items, preserves
tool failures, and rejects empty/error turns instead of reporting success.
Nine new regression cases pass, including the authenticated phone protocol.
Two live Codex turns delivered the expected chat text before notifications;
the follow-up retained context and history contained both answers. Agentum's
full local suite is now 54 passed / two opt-in skips. No mobile code change was
needed for its existing `codex_message` handler. The previously running server
still needs a reload to use the updated module.

**Public release validation, 2026-10-27:** [cross-platform CI](https://github.com/priyankark/rusty-robot/actions)
is green. [Native desktop CI run](https://github.com/priyankark/rusty-robot/actions/runs/40543218651)
passed **33 tests on Linux/X11 and 33 on Windows**: 32 desktop contracts plus the
visual workflow test on each. Both runs explicitly omit secondary-monitor checks.
Hosted native runs now execute for input/backend/test changes as well as manual
dispatch. macOS has the earlier 37-execution library checkpoint and a new real
[Agentum integration](https://github.com/priyankark/agentum-cli/pull/7) AppKit pass.

The first Windows runs exposed fixture issues: unreliable inherited stdin, a
window wider than the available placement on the 1024-pixel display, and isolated
UTF-16 units in event observations that Rust's JSON parser rejects. The control
channel now uses loopback TCP, placement respects display bounds, and diagnostic
strings preserve isolated units as numeric arrays. Editor text assertions remain
exact; incomplete text is never repaired into a passing value. Two Node protocol
regressions accompany the fix. All native assertions passed on the final run.

The published benchmark report also passed actual Chromium checks for both
comparison modes, sorting, 21/13 rows, no JavaScript errors, and 390-pixel mobile
page width. Desktop and mobile viewport screenshots were visually inspected.


**Open-source packaging checkpoint, 2026-10-27:** 117 headless tests with PNG /
107 without passed, including four compiled agent-skill examples. Both Clippy
configurations, Rust 1.88 library checks, rustdoc with warnings denied, Cargo
package extraction/build, RustSec audit, 77-case upstream mapping, and archived
benchmark consistency passed locally. Native behavior is recorded separately below.
Remote CI results are available in GitHub Actions.

**Latest headless checkpoint, 2026-10-27:** after search/BMP optimizations,
**113 tests with PNG / 103 without passed**, including two new regressions.
Formatting, macOS Clippy in both feature configurations, and Linux/Windows
cross-target Clippy passed. The 36 opt-in desktop tests were not rerun for these
bitmap-only changes. See [optimization results](optimization-results.md).

**Latest native checkpoint, 2026-10-27:** clean macOS native validation, **37 test
executions passed with no omissions**, plus **111 headless tests with PNG / 101
without**. The left/right modifier regression is fixed. Linux/Windows runtime
validation remains unexecuted; their desktop CI workflow is prepared. See the
[native release checkpoint](#native-release-checkpoint--2026-10-27) below.

## Initial validation — 2026-10-26

Verified on 2026-10-26 on Apple Silicon, macOS 27.0 (26A425), Rust 1.99.1.
The upstream reference remains pinned to
`0af6073e1f1bcff865ffe52801c71647829cdc1c` and unchanged.

| Check | Result |
| --- | --- |
| Cargo tests, PNG enabled | 76 passed, 0 failed; 34 desktop tests opt-in |
| Cargo tests, PNG disabled | 70 passed, 0 failed; 34 desktop tests opt-in |
| Real macOS desktop suite | **34 passed, 0 failed, 0 ignored** in 156.27 seconds |
| Upstream coverage audit | All 77 cases mapped; source hashes unchanged |
| Formatting | Passed |
| Clippy, both feature configurations on macOS | Passed with warnings denied |
| Linux and Windows cross-target checks | Passed with PNG enabled and disabled |
| Linux and Windows cross-target Clippy | Passed with warnings denied |

The Cargo totals include 31 compile-fail API contracts. The desktop suite includes
33 original cases and one new held-modifier regression. Eight additional headless
regressions cover invalid inputs, malformed files and arithmetic boundaries.
Counts from the two feature configurations overlap; they are not additive.

The desktop run used real native input and ScreenCaptureKit capture against the
pinned Target Practice Electron app. A temporary OS virtual monitor at
`(-1280, 0)` exercised the secondary-display case. All assertions ran, including
pixel colors, full-screen origin, scroll directions, shifted symbols, select-all
replacement, Unicode, and held-modifier release. No backend was mocked.

Implementation fixes validated by the suite include macOS Retina pixel sampling,
exact sRGB color preservation, ARM64 scroll argument ordering, modifier state
across calls, and fixture activation across desktop transitions. The test helper
releases its temporary display after the command and shuts down its Electron
processes. Original test assertions were retained.

Linux and Windows GUI behavior has **not** been executed on native hosts. Their
compilation/lint results do not establish runtime parity. CI is configured to run
headless tests on all three OSes when this repository is pushed; that remote CI
has not been run in this session. See [testing.md](testing.md) for reproduction.

## Additional visual verification — 2026-10-27

Added `tests/visual_desktop.rs` and an owned Electron observation window. Eight
workflows exercise actual mouse buttons, smooth motion, held-button drag/drop,
scrolling in both directions on both axes, Unicode and multiline editing,
shortcuts, image-based clicks, input stress, and repeated one-pixel captures.
Each checkpoint saves browser observations, a Rust BMP, and an independent macOS
screenshot under `target/desktop-qa`. Screenshots of dragging, multilingual text,
and the final main-display state were visually inspected.

This pass found and addressed two text-input problems:

- A Unicode LF event was silently dropped by Chromium. All three text APIs now
  inject native Return for LF/CR; multiline text was verified in the actual UI.
- Unpaced text sometimes gained periods or lost spaces despite keydown events
  arriving. macOS Unicode typing now retains a documented 10 ms minimum interval.
  A full main-display workflow passed after this mitigation in **25.84 seconds**,
  including 200 rapid clicks and exact receipt of 1,400 Unicode scalars.

Further assertions for `unicode_tap` and high-CPM multiline text passed on the
negative-origin secondary display, as did dragging, scrolling, editing and
image-based clicking in one run. **The final secondary and full desktop reruns
remain incomplete:** later runs received unrelated pointer movement, clicks and
an `o` keystroke before the typing stage. Another run lost input partway through
typing. Native input was stopped pending an idle desktop. These runs are not
counted as passes, and the earlier 34-test result above is from October 26.
The clean native release checkpoint below now supersedes these interrupted runs.

After the changes, the headless suites still passed (76 with PNG, 70 without),
both macOS Clippy feature configurations passed, Linux and Windows all-target
Clippy passed, and the 77-case reference audit passed. The additional visual test
is opt-in, so headless runs now list **35** ignored desktop tests. No native
Windows/Linux GUI validation was performed.

## Regression expansion — 2026-10-27

Added **31 headless tests**: 13 keyboard fault-injection tests, 8 search and
coordinate tests, and 10 codec tests (6 without PNG). Exhaustive cases cover all
512 binary 3×3 images, every valid rectangular color-search region, and every
binary 2×2 pattern. Codec tests cover 1,904 roundtrips with PNG enabled, malformed
headers, truncation, checksum failures, alpha, and bit-depth conversion.

The new tests first reproduced two input cleanup bugs, then passed with the fixes:
modifier lookup could fail after earlier modifiers were pressed, and cleanup flags
could retain a modifier whose press failed. Chords now resolve modifiers before
emitting events and update active flags only after a successful press. Tests
exercise each failure position and verify that subsequent cleanup is attempted.

| Check after regression changes | Result |
| --- | --- |
| Headless Cargo tests, PNG enabled | **107 passed**, 0 failed; 35 desktop tests ignored |
| Headless Cargo tests, PNG disabled | **97 passed**, 0 failed; 35 desktop tests ignored |
| Formatting and macOS Clippy, both features | Passed |
| Linux/Windows all-target Clippy, both features | Passed (cross-target; not runtime validation) |
| Reference audit | All 77 upstream cases remain mapped |

The existing CI workflow includes these tests through Cargo discovery. Remote CI
was not run. No live input was injected during this regression expansion; the
desktop rerun limitations recorded above still apply.

## Native release checkpoint — 2026-10-27

Executed `python3 scripts/validate-desktop.py --secondary` after the modifier
fix. The runner saved `target/desktop-validation/report.json`, suite logs,
application observations, Rust captures, and independent macOS screenshots.
Its final report has `complete: true`, `passed: true`, and `omissions: []`.

| Native check | Result | Test duration |
| --- | --- | --- |
| Original desktop suite, including secondary capture | 34 passed; 0 failed/ignored | 157.75 s |
| Eight visual workflows on the main Retina display | 1 passed; 0 failed/ignored | 26.30 s |
| Same workflows on the negative-origin 1× virtual display | 1 passed; 0 failed/ignored | 25.88 s |
| Native AppKit button, text editing, undo/redo, Unicode and both Shift release orders | 1 passed; 0 failed/ignored | 4.63 s |

These are **37 executions of 36 distinct desktop tests**: the visual workflow is
deliberately repeated on two displays. Main-display captures were 2× in the
independent OS screenshots; the secondary screenshot was 1×. The virtual monitor
was at `(-1280, 0)`. Final inspection confirmed only the original display remained
and no owned fixture process was still running.

The new AppKit case first reproduced `aa` instead of `Aa` when left Shift was
released while right Shift remained held. macOS now tracks all eight physical
modifier keys separately and derives event flags from those keys. Four headless
regressions cover both release orders in every modifier family, repeated presses,
releasing an unheld opposite key, and all 256 held-key combinations. The native
test also confirms both Shift release orders produce `AaAa` after the fix.

After this change, headless validation passed **111 tests with PNG and 101
without**, including 31 compile-fail contracts. There are 36 opt-in desktop tests
on macOS. Formatting, Clippy in both feature modes, Linux/Windows cross-target
Clippy, and the 77-case upstream audit passed.

The manual `Native desktop validation` GitHub workflow now prepares Linux/X11
under Xvfb/Openbox and Windows native runners and uploads evidence on failure or
success. It has **not been remotely executed**. Its single-display runs explicitly
record omitted secondary-display tests. Other remaining release evidence includes
native Windows/Linux results, additional macOS versions and keyboard layouts,
permission denial/revocation, and physical display hot-plug behavior. Passing this
checkpoint establishes the tested macOS scope, not universal application or
cross-platform compatibility.

## Composed media and real consumer benchmarks — 2026-10-27

The shared Node addon passed asynchronous JPEG/PNG processing, queue saturation,
permit recovery, input-buffer ownership and event-loop progress contracts on
Linux, macOS and Windows. Real macOS native capture passed JPEG/PNG checks; an
owned full-screen grid additionally verified scaled coordinates and known cell
color. [Captured PNG](validation/2026-10-27-owned-rust-capture.png) and
[observation](validation/2026-10-27-owned-capture-proof.json) contain only synthetic
fixture content. Batched input passed Chromium and native AppKit workflows.

Actual VS Code and Agentum runs each performed 90 native input trials per backend:
Rust passed 90/90 in each; the original passed 60/90 in each. The separate repeated
video runs used real capture and authenticated socket transport, fixed 1440×810
JPEG quality85 and 30FPS target. Median motion delivery was 23.9FPS for Rust in
both apps, versus 9.7FPS in AirCodum and 9.5FPS in Agentum.
[Raw evidence and limits](../benchmarks/2026-10-27-consumers/README.md) distinguish
input-only tests, full stream delivery, host CPU and isolated image processing.
The resize comparison has a documented filter/fidelity difference; no equal-quality
claim is inferred solely from the JPEG quality setting.


## 2026-11-13: Node package capture isolation

On the Apple Silicon Mini (macOS 27.0 build 26A425, Node 24.22.0), two ordinary
Node host processes using the same executable path imported the development
package and requested three frames each (PNG, JPEG, PNG). All six returned valid
1280×720 images. Both JS event loops advanced during capture. Initial calls took
1.405 and 1.409 seconds including worker startup; subsequent calls took 32–80 ms.
The final PNG was visually inspected and ImageIO decoded all six output sizes.
The pre-existing Node applications remained running.

The desktop lease and permission checks were retained, using the guarded helper
from Citta commit `0b0c392`, before Citta's executable-isolation workaround. The
helper's test adapter launched both ordinary Node clients for a single authorized
capture operation; isolation came entirely from the Rusty Robot package. This
verifies the public Node entry point on this Mac, not raw `.node` imports,
standalone Rust binaries, Electron bundles, other macOS releases, or long-running
streaming stability. Private screenshots were kept locally rather than published.

Inert-worker regressions separately cover synchronous hangs, worker crashes,
host termination during a hang, bounded shared media admission, buffer ownership,
error propagation, no replay, idle process exit, and runtime cleanup. These tests
do not require desktop access. The published 0.1.3 package is unchanged; this fix
shipped in version 0.1.4.


The initial package CI attempt could not start its Apple Silicon build: GitHub
reported `macos-14-arm64-us-default` as unsupported, before running any steps.
The package build/install matrix at that time used `macos-15` for Apple Silicon, retaining
`MACOSX_DEPLOYMENT_TARGET=14.0`. GitHub [retired macOS 14 runners on November 2,
2026](https://github.com/actions/runner-images/issues/13518). This is a runner
migration, not evidence of runtime verification on macOS 14. Superseded attempts
remain in Actions history and were cancelled after replacement changes.
