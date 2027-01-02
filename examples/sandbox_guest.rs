//! Guest-only endpoint for scripts/rr-sandbox. No host input or capture path.
use rusty_robot::{Bitmap, Point, Robot, ScrollUnit, TargetWindow, image::encode_png};
use serde_json::{Value, json};
use std::{
    env,
    io::{self, BufRead, Read, Write},
    process::Command,
    time::{Duration, Instant},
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

// A browser can launch asynchronously. Only observation may wait for a
// window to settle. Never retry a stale input or wait for its focus to return.
fn capture_active(observe: bool) -> Result<(TargetWindow, Bitmap)> {
    let deadline = Instant::now() + Duration::from_secs(8);
    loop {
        let window = Robot
            .windows()?
            .into_iter()
            .find(|w| w.active && w.process_id != 0);
        if let Some(w) = window {
            let frame = Robot.capture(None)?;
            match w.require_unchanged() {
                Ok(()) => return Ok((w, frame)),
                Err(e) if !observe || Instant::now() >= deadline => return Err(e.into()),
                Err(_) => {}
            }
        } else if !observe || Instant::now() >= deadline {
            return Err("No active guest window with a known owner".into());
        }
        std::thread::sleep(Duration::from_millis(100));
    }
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

// Xvfb captures omit the cursor. Mark its position on the preview copy only.
fn preview_pointer(frame: &mut Bitmap, p: Point) {
    for dy in -13..=13 {
        for dx in -13..=13 {
            let (x, y) = ((p.x + dx) as usize, (p.y + dy) as usize);
            if x >= frame.width || y >= frame.height {
                continue;
            }
            let bgra = match dx * dx + dy * dy {
                81..=121 => [194, 242, 99, 255],
                49..=80 | 122..=169 => [43, 28, 18, 255],
                _ => continue,
            };
            let start = y * frame.byte_width + x * 4;
            frame.image[start..start + 4].copy_from_slice(&bgra);
        }
    }
}

// Private interactive connection. One line of JSON events requests one frame.
// An empty reply means no pixels changed. No events or images go to disk.
fn viewer(read_only: bool) -> Result<()> {
    if !cfg!(target_os = "linux") {
        return Err("The viewer needs the private Linux display".into());
    }
    let mut input = io::stdin().lock();
    let mut output = io::stdout().lock();
    let mut previous = Vec::new();
    loop {
        let mut line = Vec::new();
        if input.by_ref().take(65537).read_until(b'\n', &mut line)? == 0 {
            return Ok(());
        }
        if line.len() > 65536 || line.last() != Some(&b'\n') {
            return Err("Bad viewer request".into());
        }
        let events: Vec<Value> = serde_json::from_slice(&line)?;
        if read_only && !events.is_empty() {
            return Err("Preview does not accept input".into());
        }
        for event in events {
            let number = |k: &str| event[k].as_i64().ok_or("Expected a number");
            match event["op"].as_str() {
                Some("click" | "scroll" | "move") => {
                    let (x, y) = (number("x")?, number("y")?);
                    if !(0..1440).contains(&x) || !(0..900).contains(&y) {
                        return Err("Outside guest display".into());
                    }
                    Robot.move_mouse(x, y)?;
                    if event["op"] == "click" {
                        Robot.mouse_click(Some("left"), false)?;
                    } else if event["op"] == "scroll" {
                        Robot.scroll(0, number("steps")?.clamp(-8, 8), ScrollUnit::WheelSteps)?;
                    }
                }
                Some("text") => {
                    let text = event["text"].as_str().ok_or("Missing text")?;
                    if text.chars().any(char::is_control) {
                        return Err("Unexpected control character".into());
                    }
                    Robot.type_string(text)?;
                }
                Some("key") => {
                    let mut mods = Vec::new();
                    if event["shift"] == true {
                        mods.push("shift");
                    }
                    if event["ctrl"] == true {
                        mods.push("control");
                    }
                    Robot.key_tap(event["key"].as_str().ok_or("Missing key")?, &mods)?;
                }
                _ => return Err("Unknown viewer event".into()),
            }
        }
        let mut frame = Robot.capture(None)?;
        if (frame.width, frame.height) != (1440, 900) {
            return Err("Unexpected guest resolution".into());
        }
        if read_only {
            preview_pointer(&mut frame, Robot.get_mouse_pos()?);
        }
        let data = if previous == frame.image {
            Vec::new()
        } else {
            let png = encode_png(&frame, true)?;
            previous = frame.image;
            png
        };
        output.write_all(&u32::try_from(data.len())?.to_be_bytes())?;
        output.write_all(&data)?;
        output.flush()?;
    }
}

fn main() -> Result<()> {
    let started = Instant::now();
    let boot = boot_id()?;
    if Robot.get_accessibility_permission()? == Some(false)
        || Robot.get_screen_capture_permission()? == Some(false)
    {
        return Err("Grant input and screen capture permissions inside the guest".into());
    }
    match env::args().nth(1).as_deref() {
        Some("viewer") => return viewer(false),
        Some("preview") => return viewer(true),
        None => {}
        _ => return Err("Unknown guest mode".into()),
    }
    let request: Value = serde_json::from_reader(io::stdin().take(65537))?;
    if request["op"] == "scroll"
        && !request["steps"]
            .as_i64()
            .is_some_and(|n| (-8..=8).contains(&n))
    {
        return Err("Scroll at most eight wheel steps per observation".into());
    }
    let (w, frame) = capture_active(request["op"] == "observe")?;
    let info = json!({"boot":boot,"window":identity(&w),"size":[frame.width,frame.height],
        "scale":[frame.scale_x,frame.scale_y],"origin":[frame.screen_x,frame.screen_y]});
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
                // End long typing inside the guest before the host's 60 s
                // transport timeout. Never interrupt an individual key tap.
                if started.elapsed() >= Duration::from_secs(45) {
                    return Err("Typing timed out. Inspect partial input before retrying.".into());
                }
                Robot.unicode_tap(ch)?;
            }
        }
        _ => return Err("Unknown guest action".into()),
    }
    Ok(())
}
