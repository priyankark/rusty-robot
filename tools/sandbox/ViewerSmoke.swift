// Compile only for the disposable loopback page in smoke.py. No visible window,
// host activation, global event taps, or input injection into host applications.
import AppKit

final class Offscreen: Viewer {
    var raised = false

    override func bringForward() {
        if raised {
            try? Data().write(to: flag("raised"))
            return
        }
        raised = true
        let content = window.contentView!
        let original = content.frame.size
        for size in [window.contentMinSize, NSSize(width: 1440, height: 976), original] {
            window.setContentSize(size)
            content.layoutSubtreeIfNeeded()
            let rect = done.frame
            precondition(rect.height >= 44 && rect.width >= 180 && content.bounds.contains(rect))
            precondition(rect.minY >= screen.frame.maxY && rect.maxX <= content.bounds.maxX - 14)
            precondition(content.hitTest(NSPoint(x: rect.midX, y: rect.midY)) === done)
            precondition(done.keyEquivalent.isEmpty)
        }
        if consume("test-close") {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { self.window.close() }
            return
        }
        if consume("test-done") {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { self.done.performClick(nil) }
            return
        }
        window.contentView?.layoutSubtreeIfNeeded()
        let box = screen.area
        let p = NSPoint(x: box.minX + box.width * 320 / 1440, y: box.maxY - box.height * 295 / 900)
        let click = NSEvent.mouseEvent(with: .leftMouseDown, location: screen.convert(p, to: nil),
            modifierFlags: [], timestamp: 0, windowNumber: window.windowNumber, context: nil,
            eventNumber: 1, clickCount: 1, pressure: 1)!
        screen.mouseDown(with: click)
        if preview {
            precondition(!screen.accepting && !screen.armed && screen.events.isEmpty)
            precondition(done.attributedTitle.string == "Hide Preview")
            return
        }
        precondition(screen.armed && screen.events.count == 1)
        func key(_ value: String, code: UInt16 = 0, flags: NSEvent.ModifierFlags = []) {
            let event = NSEvent.keyEvent(with: .keyDown, location: .zero, modifierFlags: flags,
                timestamp: 0, windowNumber: window.windowNumber, context: nil, characters: value,
                charactersIgnoringModifiers: value, isARepeat: false, keyCode: code)!
            screen.forwardKey(event)
        }
        key("a", flags: .command)
        for c in "Viewer+42@Demo!" { key(String(c)) }
        key("\r", code: 36)
    }
}

@main
struct Smoke {
    static func main() {
        let app = NSApplication.shared
        app.setActivationPolicy(.prohibited)
        let viewer = Offscreen()
        app.delegate = viewer
        withExtendedLifetime(viewer) { app.run() }
    }
}
