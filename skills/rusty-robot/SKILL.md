---
name: rusty-robot
description: Use Rusty Robot for isolated background browser and desktop tasks, native mouse and keyboard input, screenshots, or integrating the Rust and Node APIs and migrating RobotJS consumers.
---

# Rusty Robot

## Choose the desktop before observing or acting

Decide before launching apps, capturing screens, changing focus or sending input.

1. **Honor an explicit choice.** “In sandbox” or “don't interrupt me” keeps
   desktop work in the guest. “Use the open Safari window on my Mac” authorizes
   that live target for this task. Reuse explicit fallback permission within
   its scope without asking twice.
2. **Default to isolation.** When the task allows, use an authorized API, CLI
   or device tool that leaves the desktop alone. Run independent GUI work in
   the sandbox automatically. Use its persistent browser to check guest logins.
   Naming an app or account alone does not authorize live desktop access.
3. **Ask once if live access is undecided.** If the task needs a live session
   or native app, or the guest fails after bounded recovery, explain the
   options and wait for permission before live access. Use the private
   handoff below for login prompts in the guest.
   If the user required isolation, report the limitation without proposing a
   live switch. Without approval, continue independent work and pause only
   the blocked step.

On a permitted switch, discard old frames, coordinates and tokens. Verify the
new target and check the last action's outcome before retrying. If the user
takes back focus, stop live input and let them keep control. Desktop access
alone never authorizes sending, publishing or deleting.

For the [sandbox](references/sandbox.md), start with `rr-sandbox status` and
follow the guest workflow. When a person needs to step in, follow the
[private handoff rules](references/sandbox.md#private-handoff). Before opening
the viewer, tell the user which app needs attention, what to do, how to tell
they're finished and where to click **Done & Resume**. The launcher never
falls back to host input.

## Native integrations

Use `rusty-robot-desktop` (import `rusty_robot`) or
`@priyankark/rusty-robot` from https://github.com/priyankark/rusty-robot.
Preserve authentication, focus policy and input ownership. Run these checks
only on the selected desktop.

1. Identify OS, interactive session, crate revision, and the consumer's current
   input/capture path. Start with permission queries, display enumeration, and
   cursor position. Confirm the session is unlocked and the owned target has focus
   before input; an available display alone does not establish either.
   `Option<bool>::None` means the platform has no corresponding
   permission API, not that access is granted.
2. For Rust, read [Rust API recipes](references/rust-api.md). For Node/TypeScript,
   also read [consumer integration](references/node-integration.md). Pin the published package version; use a release commit for source builds.
3. Compile the smallest real consumer path. Use an owned test window for live
   input. Assert what the target app received, not merely a successful API return.
   Reuse existing task authorization; this skill adds no permission to message,
   publish, or operate unrelated applications.
4. Add regressions at the boundary that failed: Rust contracts, adapter forwarding,
   input ownership, event ordering, or native delivery. Record executed tests,
   platform, display scale, skipped cases, and meaningful limitations separately.

## Non-obvious contracts

- `Robot` is a stateless unit struct. Delays and held-input state are process-wide.
  Serialize an automation sequence in the consumer; individual API locks do not
  make a multi-call sequence atomic. Release held keys/buttons during cancellation.
- Desktop positions are signed logical coordinates. Bitmap positions are unsigned
  physical pixels. Preserve `screen_x`, `screen_y`, `scale_x`, `scale_y`; use bitmap
  conversion methods for image-based clicks. A capture rectangle must fit inside
  one display. `capture(None)` selects the main display, not the entire desktop.
- `get_pixel_color` accepts nonnegative main-display coordinates. For a monitor
  at a negative origin, use `capture(Some(rect))` and bitmap `color_at`.
- A key is named `enter`, not `return`; modifiers include `command`, `control`,
  `alt`, and `shift`. Use `type_string` for Unicode text, `key_tap` for shortcuts.
  macOS `type_string` batches up to 20 UTF-16 units per native event with a 10 ms minimum interval per batch. Newlines use Return events. `type_string_delayed` retains per-scalar pacing.
- `drag_mouse` moves with a held button; callers still press/release it. When
  adapting a stream of mouse events, track the held button and use drag movement.
- Bitmap storage is BGR/BGRA with row stride; it is not tightly packed RGBA.
  Search ignores alpha. Pixel strings are six-digit RGB without `#`.
- OS differences matter: macOS 14+ needs Accessibility and Screen Recording;
  Linux needs X11/XTest and `DISPLAY` (no native Wayland); Windows needs an
  interactive desktop. Do not treat cross-compilation as native verification.
- Measure consumer workloads before replacing capture: recorded macOS one-pixel
  and small-region captures were slower than RobotJS. Avoid per-pixel captures;
  capture once and search the bitmap when appropriate.

For library changes, run `cargo test --all-features --locked`, the corresponding
`--no-default-features` run, fmt and Clippy. Native test instructions and benchmark
limitations live in the repository's `docs/testing.md` and `docs/benchmarks.md`.

## Native media for Node hosts

Use `crates/rusty-robot-media` for Rust capture/resize/hash/encode and the shared
`crates/rusty-robot-node` bridge for Node apps. Install `@priyankark/rusty-robot@0.1.4` for verified
prebuilt binaries, or build from source with `node scripts/build-node.cjs`.
`await addon.captureFrame(1440, 85, previousFingerprint, forceRefresh, 'jpeg')`
returns dimensions, fingerprint and optional `data`. Missing data means unchanged;
force a periodic refresh for recovering subscribers. `resizeImage` accepts JPEG/PNG.
Pixel work runs on workers with two outstanding jobs maximum and four resize threads.
Keep one live capture in flight, drop obsolete results after stop/settings changes,
and handle queue rejection. Do not silently fall back to JS when Rust is selected.
Benchmark real socket delivery with fixed dimensions/quality/FPS; distinguish host
CPU from subprocess/system CPU and invalid output from successful delivery.
