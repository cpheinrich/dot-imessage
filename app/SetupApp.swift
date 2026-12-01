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

    func copyDotInstructions() {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(
            "Use https://github.com/cpheinrich/dot-imessage/blob/main/skill/SKILL.md " +
            "on your cloud computer to read and send my iMessages through BlueBubbles. " +
            "Keep local computer access off. Ask me to enter the BlueBubbles server URL and " +
            "password into the cloud CLI privately; do not ask me to paste the password in chat.",
            forType: .string
        )
        status = "Copied instructions for Dot."
    }

    func confirmedSelfTest() {
        UserDefaults.standard.set(true, forKey: "completedSelfTest")
        status = ""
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
                self.status = "BlueBubbles verified. Local setup command installed."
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
        guard !number.isEmpty else {
            testResult = "Enter your own 10-digit US number or an international number starting with +."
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
                    stepLabel(3, "Connect Dot")
                }
                .frame(width: 165, alignment: .leading)
                Divider()
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        content
                            .font(.system(size: 16))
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
            HStack {
                if model.step > 0 && model.step < 3 {
                    Button("Back") { model.step -= 1 }
                }
                Spacer()
                primaryAction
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

    private func primaryButton(_ title: String, enabled: Bool = true,
                               action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Text(title)
                .font(.headline)
                .foregroundStyle(.white)
                .frame(minWidth: 250, minHeight: 42)
                .background(.blue, in: RoundedRectangle(cornerRadius: 9))
        }
        .buttonStyle(.plain)
        .disabled(!enabled)
        .opacity(enabled ? 1 : 0.45)
    }

    @ViewBuilder private var primaryAction: some View {
        switch model.step {
        case 0:
            primaryButton("Install and verify", enabled: !model.busy) { model.install() }
        case 1:
            primaryButton("Check connection — Continue", enabled: !model.busy) { model.doctor(advance: true) }
        case 2:
            if model.testMayHaveSent {
                primaryButton("I received it — Continue") { model.confirmedSelfTest() }
            } else {
                primaryButton("Send one self-test", enabled: !model.busy && !model.testAttempted) {
                    model.sendSelfTest()
                }
            }
        default:
            primaryButton("Done") { NSApp.terminate(nil) }
        }
    }

    @ViewBuilder private var content: some View {
        switch model.step {
        case 0:
            Text("Install the verified BlueBubbles app and local setup command.")
                .font(.title3)
            Text("This downloads the pinned BlueBubbles release from its official GitHub page and verifies its signature. The app will not send messages during installation.")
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
                Button("Open Messages") { model.openMessages() }
                Button("Open Automation settings") { model.openAutomation() }
            }
        case 2:
            Text("Verify an iMessage to yourself")
                .font(.title3)
            Text("Send one self-test to your own iMessage number. API acceptance is not proof of delivery; check the reference in Messages. A timeout is ambiguous, so do not retry automatically.")
            TextField("Your iMessage number: 10-digit US or +country code", text: $model.ownNumber)
                .textFieldStyle(.roundedBorder)
            if !model.testResult.isEmpty {
                Text(model.testResult).textSelection(.enabled)
            }
        default:
            Text("Connect Dot without Mac access")
                .font(.title3)
            Text("In BlueBubbles, change the proxy service from LAN URL to Cloudflare. Copy the HTTPS server URL from its dashboard. Keep BlueBubbles and this signed-in Mac running.")
            Text("Dot can use the repo's remote CLI on its cloud computer to read and send iMessages. Enter the URL and BlueBubbles password privately in that computer, then run its connection check. Do not paste the password into chat.")
            Text("This gives Dot access to the BlueBubbles API and your message history, but not to your Mac's files. The Cloudflare URL may change when BlueBubbles restarts.")
                .foregroundStyle(.secondary)
            HStack {
                Button("Open BlueBubbles") { model.showBlueBubbles() }
                Button("Copy instructions for Dot") { model.copyDotInstructions() }
            }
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
