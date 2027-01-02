// macOS client for the Linux guest. Only a focused NSView receives input.
// stdin/stdout are private pipes to the guest, never a terminal or log.
import AppKit

enum LinkError: Error { case badFrame }

struct Link {
    static func read(_ count: Int) throws -> Data {
        var bytes = Data()
        while bytes.count < count {
            guard let chunk = try FileHandle.standardInput.read(upToCount: count - bytes.count),
                  !chunk.isEmpty else { throw LinkError.badFrame }
            bytes.append(chunk)
        }
        return bytes
    }

    static func exchange(_ events: Data) throws -> CGImage? {
        try FileHandle.standardOutput.write(contentsOf: events + Data([10]))
        let length = try read(4).reduce(0) { ($0 << 8) | Int($1) }
        if length == 0 { return nil }
        guard length <= 8_000_000,
              let provider = CGDataProvider(data: try read(length) as CFData),
              let image = CGImage(pngDataProviderSource: provider, decode: nil,
                                  shouldInterpolate: true, intent: .defaultIntent),
              image.width == 1440, image.height == 900 else { throw LinkError.badFrame }
        return image
    }
}

final class Desktop: NSView {
    var events = [[String: Any]]()
    var pixels: CGImage? { didSet { needsDisplay = true } }
    var accepting = true
    var armed = false
    var wheel = CGFloat.zero
    override var acceptsFirstResponder: Bool { true }
    var area: CGRect {
        let scale = min(bounds.width / 1440, bounds.height / 900)
        return CGRect(x: bounds.midX - 720 * scale, y: bounds.midY - 450 * scale,
                      width: 1440 * scale, height: 900 * scale)
    }

    override func draw(_ dirtyRect: NSRect) {
        NSColor.black.setFill()
        bounds.fill()
        if let image = pixels { NSGraphicsContext.current?.cgContext.draw(image, in: area) }
    }

    override func performKeyEquivalent(with event: NSEvent) -> Bool {
        if event.modifierFlags.contains(.command),
           ["l", "a", "t", "r", "f", "z"].contains(event.charactersIgnoringModifiers?.lowercased() ?? "") {
            keyDown(with: event)
            return true
        }
        return super.performKeyEquivalent(with: event)
    }

    func pointer(_ event: NSEvent, _ op: String, steps: Int = 0) {
        let p = convert(event.locationInWindow, from: nil)
        let box = area
        guard accepting, pixels != nil, box.contains(p) else { return }
        if op == "click" {
            window?.makeFirstResponder(self)
            armed = true
        }
        if op == "move", events.last?["op"] as? String == op { events.removeLast() }
        events.append(["op": op, "x": min(1439, Int((p.x - box.minX) * 1440 / box.width)),
                       "y": max(0, 899 - Int((p.y - box.minY) * 900 / box.height)), "steps": steps])
    }

    override func mouseDown(with event: NSEvent) { pointer(event, "click") }
    override func mouseMoved(with event: NSEvent) { pointer(event, "move") }
    override func scrollWheel(with event: NSEvent) {
        wheel += event.scrollingDeltaY / (event.hasPreciseScrollingDeltas ? 28 : 1)
        let steps = Int(wheel)
        wheel -= CGFloat(steps)
        if steps != 0 { pointer(event, "scroll", steps: steps) }
    }

    override func keyDown(with event: NSEvent) {
        // Never forward keystrokes merely because a handoff came to the front.
        guard accepting, armed, window?.isKeyWindow == true else { return }
        forwardKey(event)
    }

    func forwardKey(_ event: NSEvent) {
        let special: [UInt16: String] = [36:"enter", 76:"enter", 48:"tab", 51:"backspace",
            117:"delete", 53:"escape", 123:"left", 124:"right", 125:"down", 126:"up",
            115:"home", 119:"end", 116:"pageup", 121:"pagedown"]
        let flags = event.modifierFlags
        let ctrl = flags.contains(.control) || flags.contains(.command)
        let plain = event.charactersIgnoringModifiers?.lowercased() ?? ""
        if let key = special[event.keyCode] ?? (ctrl && plain.utf8.count == 1 ? plain : nil) {
            events.append(["op":"key", "key":key, "shift":flags.contains(.shift), "ctrl":ctrl])
        } else if !ctrl, let text = event.characters, !text.isEmpty,
                  text.rangeOfCharacter(from: .controlCharacters) == nil,
                  text.rangeOfCharacter(from: .init(charactersIn: "\u{F700}"..."\u{F8FF}")) == nil {
            events.append(["op":"text", "text":text])
        }
    }
}

// Keep this separate from the guest image and never bind Return to release.
final class ResumeButton: NSButton {
    override func draw(_ dirtyRect: NSRect) {
        let fill = NSColor(srgbRed: 0.39, green: 0.95, blue: 0.76, alpha: 1)
        (isHighlighted ? fill.shadow(withLevel: 0.2) ?? fill : fill).setFill()
        NSBezierPath(roundedRect: bounds, xRadius: 12, yRadius: 12).fill()
        super.draw(dirtyRect)
    }
}

class Viewer: NSObject, NSApplicationDelegate, NSWindowDelegate {
    let folder = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
    let preview = CommandLine.arguments.last == "preview"
    let screen = Desktop()
    let window = NSWindow(contentRect: .zero, styleMask: [.titled, .closable, .resizable, .miniaturizable],
                          backing: .buffered, defer: false)
    let done = ResumeButton(title: "Done & Resume", target: nil, action: nil)
    var finishing = false
    var outstanding: TimeInterval?
    var timer: Timer?

    func flag(_ name: String) -> URL { folder.appendingPathComponent(name) }
    func consume(_ name: String) -> Bool {
        do { try FileManager.default.removeItem(at: flag(name)); return true }
        catch { return false }
    }

    func configureWindow() {
        window.title = preview ? "Rusty Robot — Sandbox preview" : "Rusty Robot — Private sandbox"
        screen.accepting = !preview
        window.delegate = self
        window.collectionBehavior = [.moveToActiveSpace, .fullScreenAuxiliary]
        window.isReleasedWhenClosed = false
        window.acceptsMouseMovedEvents = !preview
        window.contentMinSize = NSSize(width: 620, height: 430)
        let barHeight: CGFloat = 76
        let available = NSScreen.main?.visibleFrame.size ?? NSSize(width: 1280, height: 800)
        let scale = min(preview ? 0.65 : 1, available.width * 0.9 / 1440, (available.height - barHeight - 62) / 900)
        window.setContentSize(NSSize(width: 1440 * scale, height: 900 * scale + barHeight))
        window.center()
        let content = window.contentView!
        let bar = NSBox()
        bar.boxType = .custom
        bar.borderWidth = 0
        bar.fillColor = NSColor(srgbRed: 0.07, green: 0.11, blue: 0.17, alpha: 1)
        let pause = NSImageView()
        pause.image = NSImage(systemSymbolName: preview ? "eye.fill" : "pause.circle.fill", accessibilityDescription: nil)
        pause.symbolConfiguration = .init(pointSize: 28, weight: .medium)
        pause.contentTintColor = NSColor(srgbRed: 1, green: 0.77, blue: 0.33, alpha: 1)
        let heading = NSTextField(labelWithString: preview ? "Sandbox preview" : "Automation paused")
        heading.font = .systemFont(ofSize: 17, weight: .semibold)
        heading.textColor = .white
        let note = NSTextField(labelWithString: preview
            ? "View only. Automation continues when hidden."
            : "Click inside to type. Close to stay paused.")
        note.font = .systemFont(ofSize: 13)
        note.textColor = NSColor(white: 0.84, alpha: 1)
        let labels = NSStackView(views: [heading, note])
        labels.orientation = .vertical
        labels.alignment = .leading
        labels.spacing = 3

        done.target = self
        done.action = #selector(resume)
        done.isBordered = false
        let title = preview ? "Hide Preview" : "Done & Resume"
        let label = preview ? title : "▶  " + title
        done.attributedTitle = NSAttributedString(string: label, attributes: [
            .font: NSFont.systemFont(ofSize: 17, weight: .bold), .foregroundColor: bar.fillColor
        ])
        done.setAccessibilityLabel(title)
        done.toolTip = preview ? "Keep working in the background" : "Close the viewer and return control to Rusty Robot"
        for view in [bar, screen, pause, labels, done] as [NSView] {
            view.translatesAutoresizingMaskIntoConstraints = false
            content.addSubview(view)
        }
        NSLayoutConstraint.activate([
            bar.topAnchor.constraint(equalTo: content.topAnchor),
            bar.heightAnchor.constraint(equalToConstant: barHeight),
            bar.leadingAnchor.constraint(equalTo: content.leadingAnchor),
            bar.trailingAnchor.constraint(equalTo: content.trailingAnchor),
            screen.topAnchor.constraint(equalTo: bar.bottomAnchor),
            screen.bottomAnchor.constraint(equalTo: content.bottomAnchor),
            screen.leadingAnchor.constraint(equalTo: content.leadingAnchor),
            screen.trailingAnchor.constraint(equalTo: content.trailingAnchor),
            pause.leadingAnchor.constraint(equalTo: bar.leadingAnchor, constant: 18),
            pause.centerYAnchor.constraint(equalTo: bar.centerYAnchor),
            labels.leadingAnchor.constraint(equalTo: pause.trailingAnchor, constant: 12),
            labels.centerYAnchor.constraint(equalTo: bar.centerYAnchor),
            labels.trailingAnchor.constraint(lessThanOrEqualTo: done.leadingAnchor, constant: -12),
            done.widthAnchor.constraint(equalToConstant: 204),
            done.heightAnchor.constraint(equalToConstant: 48),
            done.trailingAnchor.constraint(equalTo: bar.trailingAnchor, constant: -16),
            done.centerYAnchor.constraint(equalTo: bar.centerYAnchor)
        ])
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        configureWindow()
        timer = Timer.scheduledTimer(withTimeInterval: preview ? 0.2 : 0.08, repeats: true) { [weak self] _ in
            self?.tick()
        }
        tick()
    }

    func bringForward() {
        window.deminiaturize(nil)
        if !preview {
            NSApp.activate(ignoringOtherApps: true)
            window.makeKeyAndOrderFront(nil)
        }
        window.orderFrontRegardless()
    }

    func windowDidResignKey(_ notification: Notification) { screen.armed = false }
    func windowWillClose(_ notification: Notification) { NSApp.terminate(nil) }

    @objc func resume() {
        if preview { NSApp.terminate(nil); return }
        finishing = true
        screen.accepting = false
        done.isEnabled = false
        tick()
    }

    func tick() {
        if consume("front") { bringForward() }
        if consume("detach") { resume(); return }
        if let started = outstanding {
            if ProcessInfo.processInfo.systemUptime - started > 15 { NSApp.terminate(nil) }
            return
        }
        if finishing && screen.events.isEmpty {
            // Only release after the guest has acknowledged all queued input.
            _ = consume("paused")
            NSApp.terminate(nil)
            return
        }
        // Let the guest acknowledge a click before forwarding queued typing.
        // Otherwise a selection shortcut can race the field's mouse-up handler.
        let count = screen.events.firstIndex { $0["op"] as? String == "click" }
            .map { $0 + 1 } ?? screen.events.count
        let batch = Array(screen.events.prefix(count))
        guard let data = try? JSONSerialization.data(withJSONObject: batch) else {
            NSApp.terminate(nil)
            return
        }
        screen.events.removeFirst(count)
        outstanding = ProcessInfo.processInfo.systemUptime
        DispatchQueue.global(qos: .userInitiated).async {
            do {
                let image = try Link.exchange(data)
                DispatchQueue.main.async {
                    self.outstanding = nil
                    let first = self.screen.pixels == nil
                    if let image { self.screen.pixels = image }
                    if first {
                        guard image != nil else { NSApp.terminate(nil); return }
                        self.bringForward()
                        try? Data().write(to: self.flag("ready"))
                    }
                }
            } catch {
                DispatchQueue.main.async { NSApp.terminate(nil) }
            }
        }
    }
}

#if !OFFSCREEN_TEST
@main
struct Main {
    static func main() {
        signal(SIGPIPE, SIG_IGN)
        let app = NSApplication.shared
        let viewer = Viewer()
        app.setActivationPolicy(viewer.preview ? .accessory : .regular)
        let menu = NSMenu()
        let item = menu.addItem(withTitle: "Rusty Robot", action: nil, keyEquivalent: "")
        let actions = NSMenu()
        actions.addItem(withTitle: viewer.preview ? "Hide Preview" : "Close and keep paused", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        actions.addItem(withTitle: viewer.preview ? "Quit Preview" : "Quit and keep paused", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        item.submenu = actions
        app.mainMenu = menu
        app.delegate = viewer
        withExtendedLifetime(viewer) { app.run() }
    }
}
#endif
