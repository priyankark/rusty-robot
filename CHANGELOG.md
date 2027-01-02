# Changelog

## 0.1.6 — 2027-01-01

- Query macOS foreground ownership synchronously for tools without an AppKit event loop. Check clipboard ownership before rollback.
- Check image dimensions before decoding, respect cancellation before pressing a drag button and protect archived benchmark output.
- Wait for the first guest window when observing, bound scroll steps and improve status reporting during startup.
- Clarify how to install the CUA and Rusty Robot skills, choose a desktop and resume after sign-in.
- Restore the guest display when reopening a paused handoff and stop long automated typing operations between characters after 45 seconds.
- Update Rust dependencies and the native Electron test fixture. Expand dependency audits to both benchmark tools and the fixture.

## 0.1.5 — 2027-01-01

- Run Chromium and Rusty Robot on a private Linux desktop with the optional [sandbox launcher](https://github.com/priyankark/rusty-robot/blob/v0.1.5/docs/sandbox.md) from the source checkout.
- Watch background work with a read-only `rr-sandbox preview` window and use `rr-sandbox hide` to continue out of sight.
- Bring the guest forward on macOS for sign-in with `rr-sandbox open --wait`. Closing keeps automation paused until an explicit release.
- Teach the Rusty Robot and computer-use skills to guide handoffs and ask before unapproved live desktop access.
- Add `TargetWindow::require_unchanged` for focus, title and geometry checks before input.

## 0.1.4 — 2026-12-30

- Update serde_json, rustix, url and other locked dependencies with published security advisories.
- Isolate Node package capture on macOS 27+ to avoid competing ScreenCaptureKit clients sharing an executable path. Keep the public API, synchronous native validation, two-job media bound and four-thread resize pool; add worker deadlines, cleanup and no-replay regression coverage.

- Add literal paste with clipboard restoration, including a native macOS adapter.
- Add window discovery, activation, focus checks, and polling with timeouts.
- Add scoped input sessions that release held keys/buttons on cancellation and errors.
- Add explicit pixel/wheel scroll units without changing legacy scrolling.
- Expose in-memory PNG and optional Rust media processing with resized coordinate metadata.
- Bound macOS fallback capture regions with padding for tiny crops.

## 0.1.3 — 2026-10-28

- Capture requested regions directly on macOS 15.2+ instead of enumerating windows and copying the full display for every screenshot; retain the macOS 14 path.
- Convert tagged screenshot pixels to sRGB with a shared Core Image context, nearest-neighbor sampling, and explicit render completion/error checks.
- Add image-rendering regressions and live palette, fine-pattern, tiny-region, cursor-exclusion, and display-edge capture verification.
- Publish a standalone benchmark report with plain-language metrics, paired XCap comparisons, and a concise README summary.
- Stabilize the Linux Xvfb test fixture by disabling unavailable GPU rendering in hosted CI.

## 0.1.2 — 2026-10-27

- Publish the core as `rusty-robot-desktop` with the `rusty_robot` import and author `priyankark`.
- Use the `@priyankark/rusty-robot` npm namespace.
- Add a shared Node package containing prebuilt native binaries for seven OS/architecture targets.
- Verify selected binary integrity and report unsupported OS/libc baselines explicitly.
- Validate clean, script-free package installs on each target with minimum and current supported Node versions.
- Preserve the existing native runtime, input semantics, and media algorithms.

## 0.1.1 — 2026-10-27

- Make release checksums directly verifiable alongside downloaded archives.
- Bound Linux desktop CI package installation and use the validated Ubuntu runner.
- Keep core, media, and Node bridge versions aligned for consumer releases.
- Runtime behavior and the published 0.1.0 benchmark measurements are unchanged.

## 0.1.0 — 2026-10-27

Initial public preview of the Rust RobotJS port.

- Mouse, keyboard, Unicode, display enumeration, capture, and permission APIs.
- Rust bitmap search and BMP/optional PNG codecs with signed/DPI coordinates.
- macOS, Linux/X11, and Windows backends; platform validation is tracked separately.
- 77 mapped upstream cases, exhaustive regressions, and opt-in native GUI fixtures.
- Public 21-operation benchmark data, report, and reproducible runner.
- Agent skill, contributor guide, CI, documentation deployment, and release packaging.
- Composable Rust media and Node-API crates: bounded asynchronous capture/resize/hash/encode.
- Batched macOS Unicode insertion, preserving scalar boundaries and native Return events.
- Real AirCodum/Agentum input and streaming comparison with raw evidence.

Known limits: native Wayland unsupported; macOS small captures are slower than
RobotJS; Unicode typing has a macOS pacing floor; pre-1.0 APIs may change.
