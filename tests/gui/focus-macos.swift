// Dedicated hosted Mac only. Two small .app bundles report their own
// activation independently of Rusty Robot. No screen capture or input.
import AppKit

let app = NSApplication.shared
let bundle = Bundle.main.bundleURL
let marker = bundle.deletingPathExtension()
let left = bundle.lastPathComponent.hasPrefix("First")
let window = NSWindow(contentRect: NSRect(x: left ? 30 : 370, y: 80, width: 300, height: 200),
                      styleMask: [.titled], backing: .buffered, defer: false)
window.title = bundle.lastPathComponent
app.setActivationPolicy(.regular)
window.makeKeyAndOrderFront(nil)
let deadline = ProcessInfo.processInfo.systemUptime + 90
var previous: Bool?
let timer = Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { _ in
    if ProcessInfo.processInfo.systemUptime > deadline ||
        !FileManager.default.fileExists(atPath: bundle.path) {
        app.terminate(nil)
        return
    }
    let active = app.isActive && window.isKeyWindow
    if previous != active {
        let state = "\(ProcessInfo.processInfo.processIdentifier) \(active)"
        try! state.write(to: marker, atomically: true, encoding: .utf8)
        previous = active
    }
}
app.run()
