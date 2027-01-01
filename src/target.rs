use crate::{Rect, Result, Robot, error::err, platform};
/// Native window identity and observed logical desktop bounds. Identity is
/// validated against the owning PID on every operation; OS IDs may be recycled.
#[derive(Debug, Clone)]
pub struct TargetWindow {
    pub id: u64,
    pub process_id: u32,
    pub bounds: Rect,
    pub title: String,
    pub active: bool,
}
impl Robot {
    /// Enumerate visible top-level windows without activating any of them.
    pub fn windows(&self) -> Result<Vec<TargetWindow>> {
        platform::windows()
    }
}
impl TargetWindow {
    pub fn refresh(&self) -> Result<Self> {
        platform::windows()?
            .into_iter()
            .find(|w| w.id == self.id && w.process_id == self.process_id)
            .ok_or_else(|| err("Target window disappeared or changed owner"))
    }
    /// Explicit request; foreground restrictions can deny it. Re-observe before input.
    /// On macOS this activates the owner application; verify the desired window
    /// with refresh/require_active afterwards when the app has multiple windows.
    pub fn activate(&self) -> Result<()> {
        let current = self.refresh()?;
        platform::activate_window(&current)
    }
    /// Recheck the owner, active state, title and logical bounds of the observed
    /// window before acting on a frame. This never activates a window. An unchanged
    /// window can still display different content or have a different field focused.
    pub fn require_unchanged(&self) -> Result<()> {
        let current = self.refresh()?;
        if self.matches_observation(&current) {
            Ok(())
        } else {
            Err(err("Window changed or lost focus. Observe again."))
        }
    }
    fn matches_observation(&self, current: &Self) -> bool {
        let (a, b) = (self.bounds, current.bounds);
        self.active
            && current.active
            && self.id == current.id
            && self.process_id != 0
            && self.process_id == current.process_id
            && self.title == current.title
            && (a.x, a.y, a.width, a.height) == (b.x, b.y, b.width, b.height)
    }
    /// Checks the foreground window now, not the focused control or unlocked state.
    /// Focus can still change between this check and an input call.
    pub fn require_active(&self) -> Result<()> {
        if self.refresh()?.active {
            Ok(())
        } else {
            Err(err("Target window is not active"))
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn input_requires_the_same_active_window() {
        let w = TargetWindow {
            id: 1,
            process_id: 42,
            active: true,
            title: "Form".into(),
            bounds: Rect {
                x: -20,
                y: 0,
                width: 700,
                height: 400,
            },
        };
        assert!(w.matches_observation(&w));
        for mutate in [
            (|a: &mut TargetWindow| a.id += 1) as fn(&mut TargetWindow),
            |a| a.process_id += 1,
            |a| a.active = false,
            |a| a.title.clear(),
            |a| a.bounds.x += 1,
            |a| a.bounds.y += 1,
            |a| a.bounds.width += 1,
            |a| a.bounds.height += 1,
        ] {
            let mut changed = w.clone();
            mutate(&mut changed);
            assert!(!w.matches_observation(&changed));
        }
        let unknown = TargetWindow { process_id: 0, ..w };
        assert!(!unknown.matches_observation(&unknown));
    }
}
