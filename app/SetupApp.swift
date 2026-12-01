import AppKit
import SwiftUI

final class SetupModel: ObservableObject {
    @Published var step = 0
    @Published var busy = false
    @Published var status = ""
    @Published var ownNumber = ""
    @Published var testResult = ""
    @Published var testMayHaveSent = false
    @Published var testAttempted = false

    private let home = FileManager.default.homeDirectoryForCurrentUser

    init() {
        let installed = home.appendingPathComponent(".local/bin/dot-imessage").path
        if UserDefaults.standard.bool(forKey: "completedSelfTest"),
           FileManager.default.fileExists(atPath: installed) {
            step = 3
            testMayHaveSent = true
            testAttempted = true
            testResult = "Self-test confirmed on this Mac."
        }
    }

    private var repo: URL {
        Bundle.main.resourceURL!.appendingPathComponent("repo", isDirectory: true)
    }

    private var command: URL {
        home.appendingPathComponent(".local/bin/dot-imessage")
    }

    private var blueBubblesURL: URL {
        let system = URL(fileURLWithPath: "/Applications/BlueBubbles.app")
        if FileManager.default.fileExists(atPath: system.path) { return system }
        return home.appendingPathComponent("Applications/BlueBubbles.app")
    }

    func openMessages() {
        NSWorkspace.shared.open(URL(fileURLWithPath: "/System/Applications/Messages.app"))
    }

    func openFullDiskAccess() {
        openSettings("Privacy_AllFiles")
    }

    func revealBlueBubbles() {
        if !NSWorkspace.shared.selectFile(blueBubblesURL.path,
                                           inFileViewerRootedAtPath: blueBubblesURL.deletingLastPathComponent().path) {
            status = "Could not reveal BlueBubbles in Finder."
        }
    }

    func openAutomation() {
        openSettings("Privacy_Automation")
    }

    func showBlueBubbles() {
        NSWorkspace.shared.open(blueBubblesURL)
    }

    func confirmedSelfTest() {
        UserDefaults.standard.set(true, forKey: "completedSelfTest")
        step = 3
    }

    private func openSettings(_ pane: String) {
        guard let url = URL(string: "x-apple.systempreferences:com.apple.preference.security?\(pane)"),
              NSWorkspace.shared.open(url) else {
            status = "Could not open System Settings. Go to Privacy & Security manually."
            return
        }
    }

    func install() {
        busy = true
        status = "Installing and verifying BlueBubbles…"
        run(repo.appendingPathComponent("setup"), ["--install-only"]) { [weak self] code, output in
            guard let self else { return }
            self.busy = false
            if code == 0 {
                self.status = "BlueBubbles verified. Local command and Dot skill installed."
                self.step = 1
                self.showBlueBubbles()
            } else {
                self.status = output.isEmpty ? "Installation failed with status \(code)." : output
            }
        }
    }

    func doctor(advance: Bool = false) {
        busy = true
        run(command, ["doctor"]) { [weak self] code, output in
            self?.busy = false
            self?.status = output.isEmpty ? "Doctor finished with status \(code)." : output
            if advance && code == 0 { self?.step = 2 }
        }
    }

    func sendSelfTest() {
        let number = ownNumber.trimmingCharacters(in: .whitespacesAndNewlines)
        guard number.range(of: "^\\+[1-9][0-9]{6,14}$", options: .regularExpression) != nil else {
            testResult = "Enter your own iMessage number in international format, starting with +."
            return
        }
        busy = true
        testMayHaveSent = false
        testResult = "Sending one self-test. If macOS asks whether BlueBubbles may control Messages, approve it to send. The first send can take a few minutes."
        run(command, ["test", "--to", number]) { [weak self] code, output in
            self?.busy = false
            self?.testMayHaveSent = code == 0 || code == 2
            self?.testAttempted = code == 0 || code == 2
            self?.testResult = output.isEmpty ? "Self-test finished with status \(code)." : output
        }
    }

    private func run(_ executable: URL, _ arguments: [String],
                     completion: @escaping (Int32, String) -> Void) {
        DispatchQueue.global(qos: .userInitiated).async {
            let process = Process()
            process.executableURL = executable
            process.arguments = arguments
            let output = Pipe()
            process.standardOutput = output
            process.standardError = output
            do {
                try process.run()
                let data = output.fileHandleForReading.readDataToEndOfFile()
                process.waitUntilExit()
                let message = String(data: data, encoding: .utf8)?
                    .trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
                DispatchQueue.main.async { completion(process.terminationStatus, message) }
            } catch {
                DispatchQueue.main.async { completion(1, error.localizedDescription) }
            }
        }
    }
}

struct FullDiskAccessDiagram: View {
    var body: some View {
        HStack(spacing: 12) {
            Image(nsImage: NSWorkspace.shared.icon(forFile:
                NSWorkspace.shared.urlForApplication(withBundleIdentifier: "com.BlueBubbles.BlueBubbles-Server")?.path
                ?? "/Applications/BlueBubbles.app"))
                .resizable()
                .frame(width: 32, height: 32)
            Text("BlueBubbles")
                .font(.headline)
            Spacer()
            ZStack(alignment: .trailing) {
                Capsule().fill(Color.gray.opacity(0.55)).frame(width: 43, height: 25)
                Circle().fill(Color.white).frame(width: 19, height: 19).padding(3)
            }
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .frame(width: 340)
        .background(.quaternary, in: RoundedRectangle(cornerRadius: 9))
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("Example: BlueBubbles with Full Disk Access switch on.")
    }
}

struct SetupView: View {
    @ObservedObject var model: SetupModel

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text("Dot iMessage Setup")
                .font(.largeTitle.bold())
            Text("Send individual iMessages from the Apple Account on this Mac.")
                .foregroundStyle(.secondary)
            Divider()
            HStack(alignment: .top, spacing: 24) {
                VStack(alignment: .leading, spacing: 13) {
                    stepLabel(0, "Install")
                    stepLabel(1, "BlueBubbles")
                    stepLabel(2, "Send a self-test")
                    stepLabel(3, "Use with Dot")
                }
                .frame(width: 165, alignment: .leading)
                Divider()
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        content
                        if !model.status.isEmpty {
                            Text(model.status)
                                .font(.callout.monospaced())
                                .textSelection(.enabled)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .padding(12)
                                .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                        }
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
            }
            Spacer(minLength: 0)
            if model.step > 0 {
                Button("Back") { model.step -= 1 }
            }
        }
        .padding(26)
        .frame(minWidth: 760, minHeight: 530)
    }

    private func stepLabel(_ index: Int, _ name: String) -> some View {
        HStack(spacing: 8) {
            Image(systemName: index < model.step ? "checkmark.circle.fill" :
                  index == model.step ? "circle.inset.filled" : "circle")
            Text(name)
        }
        .foregroundStyle(index == model.step ? .primary : .secondary)
        .fontWeight(index == model.step ? .semibold : .regular)
    }

    @ViewBuilder private var content: some View {
        switch model.step {
        case 0:
            Text("Install the verified BlueBubbles app and Dot's local send command.")
                .font(.title3)
            Text("This downloads the pinned BlueBubbles release from its official GitHub page, verifies its signature, and installs the local skill. The app will not send messages during installation.")
            Button("Install and verify") { model.install() }
                .disabled(model.busy)
        case 1:
            Text("Finish setup in BlueBubbles")
                .font(.title3)
            Text("BlueBubbles uses the Messages account on this Mac. Its wizard checks Full Disk Access; if it says Fail, open the setting below, add BlueBubbles, and turn it on. This permission also grants access to other protected files, including Mail and Safari data.")
            Text("In Full Disk Access, BlueBubbles should look like this:")
                .font(.caption)
                .foregroundStyle(.secondary)
            FullDiskAccessDiagram()
            HStack {
                Button("Open BlueBubbles") { model.showBlueBubbles() }
                Button("Open Full Disk Access") { model.openFullDiskAccess() }
                Button("Show BlueBubbles in Finder") { model.revealBlueBubbles() }
            }
            Text("In BlueBubbles, choose LAN URL and keep its default port. Set a unique password and click its small Save password button. Firebase and Private API are optional. LAN URL can make the server reachable on your local network.")
                .foregroundStyle(.secondary)
            HStack {
                Button("Check connection — Continue") { model.doctor(advance: true) }
                    .disabled(model.busy)
                Button("Open Messages") { model.openMessages() }
                Button("Open Automation settings") { model.openAutomation() }
            }
        case 2:
            Text("Verify an iMessage to yourself")
                .font(.title3)
            Text("Send one self-test to your own iMessage number. API acceptance is not proof of delivery; check the reference in Messages. A timeout is ambiguous, so do not retry automatically.")
            TextField("Your iMessage number, e.g. +15555550100", text: $model.ownNumber)
                .textFieldStyle(.roundedBorder)
            Button("Send one self-test") { model.sendSelfTest() }
                .disabled(model.busy || model.testAttempted)
            if !model.testResult.isEmpty {
                Text(model.testResult).textSelection(.enabled)
            }
            Button("I found the test reference in Messages — Continue") { model.confirmedSelfTest() }
                .disabled(!model.testMayHaveSent)
        default:
            Text("Use Dot iMessage")
                .font(.title3)
            Text("In ChatGPT Desktop, allow Dot to use this Mac. Start a new local task and ask it to use the Dot iMessage skill to send an exact message to a verified number. Keep BlueBubbles and your signed-in Mac session running.")
            Text("If the skill is not discovered, point Dot at ~/.agents/skills/dot-imessage/SKILL.md.")
                .foregroundStyle(.secondary)
        }
    }
}

final class AppLifecycle: NSObject, NSApplicationDelegate {
    private let model = SetupModel()
    private var window: NSWindow?

    func applicationDidFinishLaunching(_ notification: Notification) {
        let window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 900, height: 562),
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Dot iMessage Setup"
        window.contentView = NSHostingView(rootView: SetupView(model: model))
        window.isRestorable = false
        window.center()
        window.makeKeyAndOrderFront(nil)
        self.window = window
        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationShouldRestoreApplicationState(_ app: NSApplication) -> Bool {
        false
    }

    func applicationShouldSaveApplicationState(_ app: NSApplication) -> Bool {
        false
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        true
    }

}

@main enum DotIMessageSetupApp {
    static func main() {
        let app = NSApplication.shared
        let lifecycle = AppLifecycle()
        app.delegate = lifecycle
        app.setActivationPolicy(.regular)
        app.run()
    }
}
