//! Only run in a dedicated Mac session. The Rust process has no AppKit run
//! loop. Exercise both Launch Services switches and library activation.
#![cfg(target_os = "macos")]
use rusty_robot::{Robot, TargetWindow};
use std::{
    fs,
    path::{Path, PathBuf},
    process::Command,
    time::{Duration, Instant},
};

struct Fixture(PathBuf);

impl Fixture {
    fn create(root: &Path, name: &str) -> Self {
        let bundle = root.join(format!("{name}.app"));
        let contents = bundle.join("Contents");
        fs::create_dir_all(contents.join("MacOS")).unwrap();
        fs::copy(root.join("fixture"), contents.join("MacOS/fixture")).unwrap();
        fs::write(
            contents.join("Info.plist"),
            format!(
                r#"<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleName</key><string>{name}</string>
<key>CFBundleExecutable</key><string>fixture</string>
<key>CFBundleIdentifier</key><string>dev.rusty-robot.test.{name}.{}</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string>
</dict></plist>"#,
                std::process::id()
            ),
        )
        .unwrap();
        Self(bundle)
    }

    fn focus(&self) -> TargetWindow {
        assert!(
            Command::new("/usr/bin/open")
                .arg(&self.0)
                .status()
                .unwrap()
                .success()
        );
        self.wait_for_focus()
    }

    fn wait_for_focus(&self) -> TargetWindow {
        let end = Instant::now() + Duration::from_secs(15);
        loop {
            let state = fs::read_to_string(self.0.with_extension("")).unwrap_or_default();
            let pid = state
                .split_whitespace()
                .next()
                .and_then(|s| s.parse::<u32>().ok());
            let owned: Vec<_> = Robot
                .windows()
                .unwrap()
                .into_iter()
                .filter(|w| Some(w.process_id) == pid)
                .collect();
            if state.ends_with(" true")
                && let Some(window) = owned.iter().find(|w| w.active)
            {
                return window.clone();
            }
            assert!(
                Instant::now() < end,
                "Focus timeout for {:?}, fixture PID and key status {state:?}, visible windows {}, active {}",
                self.0.file_name(),
                owned.len(),
                owned.iter().any(|w| w.active)
            );
            std::thread::sleep(Duration::from_millis(75));
        }
    }
}

#[test]
#[ignore = "opens two owned AppKit processes and changes foreground focus"]
fn focus_follows_process_switches_without_a_run_loop() {
    assert_eq!(
        std::env::var("RUSTY_ROBOT_OWNED_MAC").as_deref(),
        Ok("1"),
        "Use only a dedicated interactive Mac test session"
    );
    // Removing this temporary directory tells the two fixtures to quit.
    let dir = tempfile::tempdir().unwrap();
    assert!(
        Command::new("swiftc")
            .args(["tests/gui/focus-macos.swift", "-o"])
            .arg(dir.path().join("fixture"))
            .status()
            .unwrap()
            .success()
    );
    let first = Fixture::create(dir.path(), "First");
    let second = Fixture::create(dir.path(), "Second");
    let a = first.focus();
    a.require_unchanged().unwrap();
    let b = second.focus();
    assert_ne!(a.process_id, b.process_id);
    assert!(!a.refresh().unwrap().active);
    assert!(a.require_active().is_err());
    assert!(a.require_unchanged().is_err());
    b.require_active().unwrap();
    let again = first.focus();
    assert_eq!(again.process_id, a.process_id);
    a.require_active().unwrap();
    assert!(b.require_active().is_err());
    assert!(b.require_unchanged().is_err());

    // No open command here. The library itself must bring Second back.
    b.activate().unwrap();
    let activated = second.wait_for_focus();
    assert_eq!(activated.process_id, b.process_id);
    b.require_active().unwrap();
    assert!(a.require_active().is_err());
    assert!(a.require_unchanged().is_err());
}
