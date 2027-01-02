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
