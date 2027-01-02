<p align="center"><img src="https://raw.githubusercontent.com/priyankark/rusty-robot/main/assets/robot.png" width="180" alt="Rusty Robot: a copper robot with a cursor on its face"></p>
<h1 align="center">Rusty Robot</h1>
<p align="center">Desktop automation in Rust. Built for tools, tests, and agents.</p>
<p align="center">
<a href="https://github.com/priyankark/rusty-robot/actions/workflows/ci.yml"><img src="https://github.com/priyankark/rusty-robot/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<a href="LICENSE.md"><img src="https://img.shields.io/badge/license-MIT-copper" alt="MIT licensed"></a>
<a href="https://priyankark.github.io/rusty-robot/api/rusty_robot/"><img src="https://img.shields.io/badge/API-Rust-orange" alt="API documentation"></a>
</p>

Rusty Robot lets you control the mouse and keyboard, capture a screen, and
find matching colors or images. Use the native
library on the current desktop, or run an agent in a separate Linux VM so
you can keep using your computer.

| I want to… | Start here |
| --- | --- |
| Give an agent desktop control | [Install a skill](#for-agents) |
| Automate a browser in the background | [Set up the sandbox](#sandbox) |
| Build a Rust application | [Rust quick start](#rust-quick-start) |
| Use JavaScript or TypeScript | [Node.js](#nodejs) |

**Which version should I install?** [GitHub v0.1.5](https://github.com/priyankark/rusty-robot/releases/tag/v0.1.5)
includes the sandbox launcher in the source checkout and a prebuilt Node archive.
[crates.io](https://crates.io/crates/rusty-robot-desktop) and
[npm](https://www.npmjs.com/package/@priyankark/rusty-robot) carry 0.1.4.
Neither package manager installs the launcher.

[API docs](https://priyankark.github.io/rusty-robot/api/rusty_robot/) ·
[Platforms](#capabilities-and-platforms) · [Benchmarks](benchmark.md) ·
[Testing](docs/validation.md) · [Contributing](CONTRIBUTING.md)

## For agents

Choose **[CUA](https://skills.sh/priyankark/rusty-robot/cua)** to operate apps and
browsers using screenshots. Run this in your project and select your agent.

```sh
npx skills add priyankark/rusty-robot --skill cua
```

Choose **[Rusty Robot](https://skills.sh/priyankark/rusty-robot/rusty-robot)** to
integrate Rust or Node, migrate from RobotJS, or write desktop tests.

```sh
npx skills add priyankark/rusty-robot --skill rusty-robot
```

These commands add instructions to your agent. For background tasks, complete
[the sandbox setup](#sandbox) too. Agents need a command runner and a way to
inspect screenshots. In Codex, try `$cua open example.org in the sandbox and
tell me the page title` or `$rusty-robot add a screenshot test to this project`.

<details>
<summary>Manual installation from a checkout</summary>

Copy the [CUA](skills/cua/SKILL.md) or [Rusty Robot](skills/rusty-robot/SKILL.md)
directory with its references. These commands install both for Codex and
preserve existing directories.

```sh
mkdir -p ~/.codex/skills
test -e ~/.codex/skills/cua || cp -R skills/cua ~/.codex/skills/
test -e ~/.codex/skills/rusty-robot || cp -R skills/rusty-robot ~/.codex/skills/
```

</details>

## Sandbox

| Mode | What happens |
| --- | --- |
| Headless sandbox (agent default) | Chromium runs in a hidden Linux VM. Your mouse and keyboard stay available. |
| Sandbox preview | On a Mac, watch the guest in a read-only window with `rr-sandbox preview`. Use `rr-sandbox hide` to keep working in the background. |
| Live desktop | The native API controls the calling process's desktop. Ask the agent explicitly to use it. Input goes to the focused app. |

The launcher supports macOS and Linux hosts with Lima. Preview and sign-in
windows require a Mac. Windows supports native desktop use.

On **Apple silicon**, start with Homebrew, Python 3.9+, Rust 1.88+ with rustup,
and Xcode Command Line Tools. The first launch downloads a Debian VM and
installs Chromium. See [setup and other hosts](docs/sandbox.md) for requirements.

```sh
git clone https://github.com/priyankark/rusty-robot.git
cd rusty-robot
brew install lima
rustup target add aarch64-unknown-linux-musl
export PATH="$PWD/scripts:$PATH"
rr-sandbox up
rr-sandbox headless https://example.org first.png
```

Open `first.png` to check the guest. Use a new filename for each observation.
For an interactive session, run `rr-sandbox browser https://example.org`
and `rr-sandbox observe step-01.png`. The browser keeps your guest profile.
If the page is still loading, observe again with a fresh filename.
The PATH change above
lasts for this shell. See [permanent setup](docs/sandbox.md#quick-start-on-apple-silicon)
to make the launcher available to your agent.

To [sign in](docs/sandbox.md#bring-the-guest-forward-for-sign-in), run
`rr-sandbox open --wait` on the Mac. Automation pauses while you sign in
inside the guest. Click **Done & Resume** to release control. Closing the
window leaves automation paused. Reopen it to finish. When done, run
`rr-sandbox stop`. The guest retains its files and logins across restarts.

## Rust quick start

With Rust 1.88 or newer, add this to `Cargo.toml`.

```toml
[dependencies]
rusty-robot-desktop = "0.1.4"
```

For `TargetWindow::require_unchanged`, replace the dependency line with
`rusty-robot-desktop = { git = "https://github.com/priyankark/rusty-robot", tag = "v0.1.5" }`.

Save this as `src/main.rs`. Running `cargo run` on an interactive desktop
captures the main display to `screen.png`. On macOS, grant Screen Recording
permission to the calling app before capture.

```rust,no_run
use rusty_robot::Robot;

fn main() -> rusty_robot::Result<()> {
    for display in Robot.get_displays()? {
        println!("{display:?}");
    }
    let capture = Robot.capture(None)?; // Main display; preserves scale and origin.
    capture.save(std::path::Path::new("screen.png"))?;
    println!("Top-left RGB: {}", capture.color_at(0, 0)?);
    Ok(())
}
```

Use `Robot.move_mouse(x, y)`, `Robot.mouse_click(Some("left"), false)`,
`Robot.key_tap("a", &["command"])` (macOS) or `&["control"]` (Windows/Linux),
and `Robot.type_string("Hello, world! 🌍")` for input. Input goes to the focused
application. [Recipes](skills/rusty-robot/references/rust-api.md) cover coordinates,
image search, held keys, and verification. Disable the default `png` feature for
BMP-only builds.

## Node.js

For the npm release, use Node 18+ (Node 22+ on Windows ARM64).

```sh
npm install @priyankark/rusty-robot@0.1.4
node -e "console.log(require('@priyankark/rusty-robot').getPermissions())"
```

The package includes prebuilt binaries for seven targets. See the
[Node guide](packages/node/README.md) for the v0.1.5 archive, supported
platforms, and asynchronous capture and resizing. To build from a checkout,
run `node scripts/build-node.cjs`.

## Capabilities and platforms

See [desktop automation recipes](docs/automation.md) to
focus a window, paste literal text, wait for a result, cancel a drag, and save a
resized screenshot with desktop coordinates.

| Area | Included |
| --- | --- |
| Mouse | Move/smooth move, click/double click, held buttons, drag, two-axis scroll |
| Keyboard | Physical keys, modifier chords, Unicode text, paced typing |
| Screen | Displays, capture, pixel reads, signed origins, Retina/DPI metadata |
| Images | Exact/tolerant color and template search, first/all/count, BMP/PNG |
| Permissions | Query and request Accessibility / Screen Recording on macOS |

| Platform | Backend | Requirements |
| --- | --- | --- |
| macOS 14+ | CoreGraphics + ScreenCaptureKit | Accessibility for input; Screen Recording for capture |
| Linux / X11 | x11rb + XTest | An X11 session with `DISPLAY`; native Wayland unsupported |
| Windows | SendInput + GDI | An interactive desktop; elevated windows may require matching privilege |

Bitmap coordinates are pixels in the returned image. Desktop coordinates are logical positions.
Use bitmap conversion methods rather than assuming a scale of one. A capture
rectangle must fit inside a single display. Text input on macOS retains a 10 ms
minimum interval per native text batch (up to 20 UTF-16 units); paced typing
retains per-character intervals. This is based on native delivery testing.

Rusty Robot implements the [RobotJS](https://github.com/octalmage/robotjs) test
contract in Rust. It is an early release. Check the [validation record](docs/validation.md)
for platform and multi-monitor coverage.

## Measured performance

<!-- benchmark-summary:start -->
On one Apple M6 Mac, the capture implementation in crate 0.1.3 returns a full-screen
RGB image in **22.31 ms versus XCap's 29.02 ms (1.30× faster)**. XCap remains faster
for small regions. Output dimensions match; color-space processing differs.
These results do not describe the published 0.1.2 binaries or other platforms.

See [benchmark.md](benchmark.md) for metric explanations, results, quality checks,
RobotJS comparisons, raw data, and reproduction steps.
<!-- benchmark-summary:end -->

## Development

```sh
cargo test --workspace --all-features --locked
cargo test --no-default-features --locked
cargo clippy --workspace --all-targets --all-features --locked -- -D warnings
```

The suite includes exhaustive bitmap/codec regressions, compile-fail contracts,
and [77 mapped upstream cases](docs/rust-port.md). Desktop tests are explicitly
opt-in and use owned test windows. See [testing](docs/testing.md),
[release process](docs/releasing.md), and [roadmap](docs/roadmap.md).

## License

[MIT](LICENSE.md), with RobotJS attribution retained in [NOTICE.md](NOTICE.md).
