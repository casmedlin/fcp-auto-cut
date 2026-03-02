import SwiftUI
import UniformTypeIdentifiers
import Foundation

@main
struct FCPAutoCutApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
                .frame(minWidth: 550, minHeight: 450)
        }
        .windowStyle(HiddenTitleBarWindowStyle())
    }
}

struct ContentView: View {
    @State private var mediaPath: String = ""
    @State private var scriptPath: String = ""
    @State private var mode: String = "match"
    @State private var engine: String = "local"
    @State private var isRunning = false
    @State private var logText: String = "Ready. Select files to begin."

    var body: some View {
        VStack(alignment: .leading, spacing: 20) {
            Text("🎬 FCP Auto-Cut")
                .font(.system(size: 28, weight: .bold, design: .rounded))
                .padding(.top, 10)

            VStack(alignment: .leading, spacing: 5) {
                Text("1. Select Media").font(.headline)
                HStack {
                    TextField("Video or Audio file...", text: $mediaPath)
                        .textFieldStyle(RoundedBorderTextFieldStyle())
                        .disabled(true)
                    Button("Browse") { selectMedia() }
                }
            }

            VStack(alignment: .leading, spacing: 5) {
                Text("2. Select Script (Optional for Jumpcut)").font(.headline)
                HStack {
                    TextField("Text script file...", text: $scriptPath)
                        .textFieldStyle(RoundedBorderTextFieldStyle())
                        .disabled(true)
                    Button("Browse") { selectScript() }
                }
            }
            .opacity(mode == "jumpcut" ? 0.5 : 1.0)

            VStack(alignment: .leading, spacing: 10) {
                Text("3. Settings").font(.headline)
                HStack {
                    Text("Mode:").frame(width: 80, alignment: .leading)
                    Picker("", selection: $mode) {
                        Text("Match Script").tag("match")
                        Text("Remove Silence (Jumpcut)").tag("jumpcut")
                    }.pickerStyle(SegmentedPickerStyle())
                }
                HStack {
                    Text("AI Engine:").frame(width: 80, alignment: .leading)
                    Picker("", selection: $engine) {
                        Text("Local Whisper").tag("local")
                        Text("OpenAI API").tag("api")
                    }.pickerStyle(SegmentedPickerStyle())
                }
            }

            Spacer()

            HStack {
                Spacer()
                Button(action: runScript) {
                    if isRunning {
                        ProgressView().controlSize(.small).padding(.trailing, 5)
                        Text("Processing...")
                    } else {
                        Text("🚀 Start Auto-Cut")
                            .bold()
                    }
                }
                .buttonStyle(.borderedProminent)
                .controlSize(.large)
                .disabled(isRunning || mediaPath.isEmpty || (mode == "match" && scriptPath.isEmpty))
                Spacer()
            }

            TextEditor(text: $logText)
                .font(.system(.caption, design: .monospaced))
                .foregroundColor(Color.gray)
                .frame(height: 100)
                .cornerRadius(5)
                .overlay(
                    RoundedRectangle(cornerRadius: 5)
                        .stroke(Color.gray.opacity(0.2), lineWidth: 1)
                )
        }
        .padding(20)
    }

    func selectMedia() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.audiovisualContent, .movie, .audio]
        panel.allowsMultipleSelection = false
        if panel.runModal() == .OK {
            mediaPath = panel.url?.path ?? ""
        }
    }

    func selectScript() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.plainText]
        panel.allowsMultipleSelection = false
        if panel.runModal() == .OK {
            scriptPath = panel.url?.path ?? ""
        }
    }

    func runScript() {
        isRunning = true
        logText = "Starting process...\n(This might take a few minutes for local transcription)\n\n"

        DispatchQueue.global(qos: .userInitiated).async {
            let process = Process()
            let pipe = Pipe()

            process.executableURL = URL(fileURLWithPath: "/bin/zsh")
            
            let scriptFolder = (mediaPath as NSString).deletingLastPathComponent
            let outputXML = scriptFolder + "/cut_timeline.fcpxml"

            let pyScriptPath = Bundle.main.path(forResource: "auto_cut_fcp", ofType: "py") ?? "/Users/casmedlin/auto_cut_fcp.py"

            var cmd = "python3 \"\(pyScriptPath)\" --input \"\(mediaPath)\" --output \"\(outputXML)\""

            if mode == "match" {
                cmd += " --text \"\(scriptPath)\""
            } else {
                cmd += " --mode jumpcut"
            }

            if engine == "local" {
                cmd += " --local"
            } else {
                cmd += " --api"
            }

            process.arguments = ["-l", "-c", "export PATH=\"/opt/homebrew/bin:/usr/local/bin:$PATH\"; \(cmd)"]
            process.standardOutput = pipe
            process.standardError = pipe

            do {
                try process.run()
                
                let outHandle = pipe.fileHandleForReading
                outHandle.readabilityHandler = { handle in
                    let data = handle.availableData
                    if data.count > 0 {
                        if let str = String(data: data, encoding: .utf8) {
                            DispatchQueue.main.async {
                                self.logText += str
                            }
                        }
                    }
                }
                
                process.waitUntilExit()
                outHandle.readabilityHandler = nil

                DispatchQueue.main.async {
                    if process.terminationStatus == 0 {
                        self.logText += "\n✅ Done! File saved to:\n\(outputXML)\nImport into Final Cut Pro."
                    } else {
                        self.logText += "\n❌ Process failed."
                    }
                    self.isRunning = false
                }
            } catch {
                DispatchQueue.main.async {
                    self.logText += "\nFailed to execute: \(error.localizedDescription)"
                    self.isRunning = false
                }
            }
        }
    }
}
