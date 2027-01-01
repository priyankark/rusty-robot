//! Guest-only endpoint for scripts/rr-sandbox. No host input or capture path.
use rusty_robot::{Bitmap, Point, Robot, ScrollUnit, TargetWindow, image::encode_png};
use serde_json::{Value, json};
use std::{
    env,
    io::{self, Read, Write},
    process::Command,
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn boot_id() -> Result<String> {
    if env::var("RR_GUEST").as_deref() != Ok("1") {
        return Err("Run scripts/rr-sandbox on the host".into());
    }
    if cfg!(target_os = "linux") {
        if env::var("DISPLAY").as_deref() != Ok(":88")
            || !Command::new("systemd-detect-virt")
                .args(["--vm", "--quiet"])
                .status()?
                .success()
        {
            return Err("Expected a virtual machine and private X display".into());
        }
        return Ok(std::fs::read_to_string("/proc/sys/kernel/random/boot_id")?
            .trim()
            .into());
    }
    if cfg!(target_os = "macos") {
        let model = Command::new("/usr/sbin/sysctl")
            .args(["-n", "hw.model"])
            .output()?;
        if model.status.success() && model.stdout.starts_with(b"VirtualMac") {
            let boot = Command::new("/usr/sbin/sysctl")
                .args(["-n", "kern.bootsessionuuid"])
                .output()?;
            if boot.status.success() && !boot.stdout.is_empty() {
                return Ok(String::from_utf8(boot.stdout)?.trim().into());
            }
        }
    }
    Err("Refusing to control a physical desktop".into())
}

fn active() -> Result<TargetWindow> {
    Robot
        .windows()?
        .into_iter()
        .find(|w| w.active && w.process_id != 0)
        .ok_or_else(|| "No active guest window with a known owner".into())
}

fn identity(w: &TargetWindow) -> Value {
    let r = w.bounds;
    json!({"id":w.id,"pid":w.process_id,"title":w.title,"bounds":[r.x,r.y,r.width,r.height]})
}

fn point(frame: &Bitmap, w: &TargetWindow, x: i64, y: i64) -> Result<Point> {
    if x < 0 || y < 0 || x as usize >= frame.width || y as usize >= frame.height {
        return Err("Pixel outside guest frame".into());
    }
    let p = frame.to_screen_point(Point { x, y }, None)?;
    let r = w.bounds;
    if !(0..r.width as i64).contains(&(p.x - r.x)) || !(0..r.height as i64).contains(&(p.y - r.y)) {
        return Err("Pixel outside active guest window".into());
    }
    Ok(p)
}

fn main() -> Result<()> {
    let boot = boot_id()?;
    if Robot.get_accessibility_permission()? == Some(false)
        || Robot.get_screen_capture_permission()? == Some(false)
    {
        return Err("Grant input and screen capture permissions inside the guest".into());
    }
    let request: Value = serde_json::from_reader(io::stdin().take(65537))?;
    let w = active()?;
    let frame = Robot.capture(None)?;
    let info = json!({"boot":boot,"window":identity(&w),"size":[frame.width,frame.height],
        "scale":[frame.scale_x,frame.scale_y],"origin":[frame.screen_x,frame.screen_y]});
    w.require_unchanged()?;
    if request["op"] == "observe" {
        let png = encode_png(&frame, true)?;
        let mut out = io::stdout().lock();
        writeln!(out, "{info}")?;
        out.write_all(&png)?;
        return Ok(());
    }
    if request["frame"] != info {
        return Err("Stale observation. Check guest boot, focus, title and geometry.".into());
    }
    let num = |k: &str| request[k].as_i64().ok_or("Expected an integer");
    match request["op"].as_str() {
        Some("click" | "scroll") => {
            let p = point(&frame, &w, num("x")?, num("y")?)?;
            Robot.move_mouse(p.x, p.y)?;
            w.require_unchanged()?;
            if Robot.get_mouse_pos()? != p {
                return Err("Guest pointer moved".into());
            }
            if request["op"] == "click" {
                Robot.mouse_click(Some("left"), false)?;
            } else {
                Robot.scroll(0, num("steps")?, ScrollUnit::WheelSteps)?;
            }
        }
        Some("key") => {
            let key = request["key"].as_str().ok_or("Missing key")?;
            let modifiers = request["modifiers"]
                .as_array()
                .ok_or("Missing modifiers")?
                .iter()
                .map(|m| m.as_str().ok_or("Invalid modifier"))
                .collect::<std::result::Result<Vec<_>, _>>()?;
            Robot.key_tap(key, &modifiers)?;
        }
        Some("type") => {
            let text = request["text"].as_str().ok_or("Missing text")?;
            if text.chars().any(char::is_control) {
                return Err("Use a separate key action for control characters".into());
            }
            for ch in text.chars() {
                w.require_unchanged()?;
                Robot.unicode_tap(ch)?;
            }
        }
        _ => return Err("Unknown guest action".into()),
    }
    Ok(())
}
