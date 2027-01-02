//! Run only in a dedicated interactive Mac session. No screen capture or input.
//! The Rust process deliberately has no AppKit run loop.
#![cfg(target_os = "macos")]
use rusty_robot::{Robot, TargetWindow};
use std::{
    path::Path,
    process::{Child, Command, Stdio},
    time::{Duration, Instant},
};

struct Fixture(Child);

impl Drop for Fixture {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}

impl Fixture {
    fn start(binary: &Path) -> Self {
        Self(
            Command::new(binary)
                .stdin(Stdio::piped())
                .stdout(Stdio::null())
                .spawn()
                .unwrap(),
        )
    }

    fn focused(&self) -> TargetWindow {
        let end = Instant::now() + Duration::from_secs(12);
        loop {
            if let Some(window) = Robot
                .windows()
                .unwrap()
                .into_iter()
                .find(|w| w.process_id == self.0.id() && w.active)
            {
                return window;
            }
            assert!(Instant::now() < end, "Fixture did not receive focus");
            std::thread::sleep(Duration::from_millis(75));
        }
    }
}

#[test]
#[ignore = "opens two owned AppKit processes and changes foreground focus"]
fn focus_follows_process_switches_without_a_run_loop() {
    let dir = tempfile::tempdir().unwrap();
    let binary = dir.path().join("focus-fixture");
    assert!(
        Command::new("swiftc")
            .args(["tests/gui/native-macos.swift", "-o"])
            .arg(&binary)
            .status()
            .unwrap()
            .success()
    );
    let first = Fixture::start(&binary);
    let a = first.focused();
    a.require_unchanged().unwrap();
    let second = Fixture::start(&binary);
    let b = second.focused();
    assert_ne!(a.process_id, b.process_id);
    assert!(!a.refresh().unwrap().active);
    assert!(a.require_active().is_err());
    assert!(a.require_unchanged().is_err());
    b.require_active().unwrap();
    a.activate().unwrap();
    first.focused();
    a.require_active().unwrap();
    assert!(b.require_active().is_err());
}
