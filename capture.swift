// Records the default mic (left) and Mac audio output (right) on one timeline.
// Writes 16 kHz stereo s16le to stdout until SIGTERM. Built for `sesh-recap record`.
// Stderr lines starting with @ are status for sesh-recap: @started, @heard 0 (mic), @heard 1 (Mac audio).
import AVFoundation
import AppKit
import CoreAudio
import ScreenCaptureKit

let rate = 16000.0
let useMic = !CommandLine.arguments.contains("--no-mic")

func say(_ s: String) { FileHandle.standardError.write((s + "\n").data(using: .utf8)!) }
func die(_ s: String) -> Never { say(s); exit(1) }
func now() -> Double { CMClockGetTime(CMClockGetHostTimeClock()).seconds }

final class Mixer {
    let q = DispatchQueue(label: "mixer")
    let t0 = now()
    var written = 0
    var bufs: [[Int16]] = [[], []]   // pending samples; index 0 is timeline position `written`
    var next = [0, 0]
    var lastReport = [0.0, 0.0]

    func add(_ ch: Int, _ s: [Int16], _ pts: Double) {
        q.async { [self] in
            var pos = Int((pts - t0) * rate)
            if abs(pos - next[ch]) < 1600 { pos = next[ch] }   // ignore timestamp jitter
            next[ch] = pos + s.count
            if now() - lastReport[ch] > 1, s.contains(where: { abs(Int($0)) > 200 }) {
                lastReport[ch] = now()
                say("@heard \(ch)")
            }
            let off = pos - written
            let skip = max(0, -off)
            if skip >= s.count { return }
            let start = off + skip, end = off + s.count
            if bufs[ch].count < end {
                bufs[ch].append(contentsOf: [Int16](repeating: 0, count: end - bufs[ch].count))
            }
            bufs[ch].replaceSubrange(start..<end, with: s[skip...])
        }
    }

    func flush(delay: Double) {
        let n = Int((now() - t0 - delay) * rate) - written
        if n <= 0 { return }
        var out = [Int16](repeating: 0, count: n * 2)
        for ch in 0..<2 {
            let m = min(n, bufs[ch].count)
            for i in 0..<m { out[i * 2 + ch] = bufs[ch][i] }
            bufs[ch].removeFirst(m)
        }
        written += n
        out.withUnsafeBytes { raw in
            var p = raw.baseAddress!, left = raw.count
            while left > 0 {
                let w = write(1, p, left)
                if w < 0 { if errno == EINTR { continue }; exit(1) }
                p += w; left -= w
            }
        }
    }
}
let mixer = Mixer()

func samples(_ sb: CMSampleBuffer) -> [Int16]? {
    guard let fmt = sb.formatDescription, let d = fmt.audioStreamBasicDescription else { return nil }
    return try? sb.withAudioBufferList { list, _ -> [Int16] in
        guard let b = list.first, let p = b.mData else { return [] }
        let bytes = Int(b.mDataByteSize)
        if d.mFormatFlags & kAudioFormatFlagIsFloat != 0 {
            let f = UnsafeBufferPointer(start: p.assumingMemoryBound(to: Float.self), count: bytes / 4)
            return f.map { Int16(max(-1, min(1, $0)) * 32767) }
        }
        return Array(UnsafeBufferPointer(start: p.assumingMemoryBound(to: Int16.self), count: bytes / 2))
    }
}

final class Mic: NSObject, AVCaptureAudioDataOutputSampleBufferDelegate {
    var session = AVCaptureSession()
    let q = DispatchQueue(label: "mic")
    func start() -> Bool {
        session.stopRunning()
        session = AVCaptureSession()
        guard let dev = AVCaptureDevice.default(for: .audio),
              let input = try? AVCaptureDeviceInput(device: dev), session.canAddInput(input) else { return false }
        let out = AVCaptureAudioDataOutput()
        out.audioSettings = [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: rate,
                             AVNumberOfChannelsKey: 1, AVLinearPCMBitDepthKey: 16,
                             AVLinearPCMIsFloatKey: false, AVLinearPCMIsBigEndianKey: false,
                             AVLinearPCMIsNonInterleaved: false]
        out.setSampleBufferDelegate(self, queue: q)
        session.addInput(input)
        guard session.canAddOutput(out) else { return false }
        session.addOutput(out)
        session.startRunning()
        say("Mic: \(dev.localizedName)")
        return session.isRunning
    }
    func captureOutput(_ o: AVCaptureOutput, didOutput sb: CMSampleBuffer, from c: AVCaptureConnection) {
        if let s = samples(sb) { mixer.add(0, s, sb.presentationTimeStamp.seconds) }
    }
}

final class System: NSObject, SCStreamOutput, SCStreamDelegate {
    var stream: SCStream?
    let q = DispatchQueue(label: "system")
    func start() async throws {
        let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: false)
        guard let display = content.displays.first else { die("No display found. Is the lid closed?") }
        let cfg = SCStreamConfiguration()
        cfg.capturesAudio = true
        cfg.excludesCurrentProcessAudio = true
        cfg.sampleRate = Int(rate)
        cfg.channelCount = 1
        cfg.width = 2; cfg.height = 2   // no video is kept
        cfg.minimumFrameInterval = CMTime(value: 1, timescale: 1)
        let s = SCStream(filter: SCContentFilter(display: display, excludingWindows: []), configuration: cfg, delegate: self)
        try s.addStreamOutput(self, type: .audio, sampleHandlerQueue: q)
        try await s.startCapture()
        stream = s
    }
    func stream(_ s: SCStream, didOutputSampleBuffer sb: CMSampleBuffer, of type: SCStreamOutputType) {
        if type == .audio, let x = samples(sb) { mixer.add(1, x, sb.presentationTimeStamp.seconds) }
    }
    func stream(_ s: SCStream, didStopWithError e: Error) {
        say("\u{7}WARNING: Mac audio capture stopped (\(e.localizedDescription)). Restarting it.")
        Task {
            try? await Task.sleep(nanoseconds: 1_000_000_000)
            do { try await start(); say("Mac audio capture restarted.") }
            catch { die("\u{7}Could not restart Mac audio capture: \(error.localizedDescription)") }
        }
    }
}

func onBuiltInSpeakers() -> Bool {
    func get(_ obj: AudioObjectID, _ sel: AudioObjectPropertySelector, _ scope: AudioObjectPropertyScope) -> UInt32? {
        var a = AudioObjectPropertyAddress(mSelector: sel, mScope: scope, mElement: kAudioObjectPropertyElementMain)
        var v: UInt32 = 0, size = UInt32(4)
        return AudioObjectGetPropertyData(obj, &a, 0, nil, &size, &v) == noErr ? v : nil
    }
    guard let dev = get(AudioObjectID(kAudioObjectSystemObject), kAudioHardwarePropertyDefaultOutputDevice, kAudioObjectPropertyScopeGlobal)
    else { return false }
    return get(dev, kAudioDevicePropertyDataSource, kAudioObjectPropertyScopeOutput) == 0x6973706B   // 'ispk'
}

if CommandLine.arguments.contains("--check") {
    print("screen recording permission: \(CGPreflightScreenCaptureAccess())")
    print("mic permission: \(AVCaptureDevice.authorizationStatus(for: .audio) == .authorized)")
    print("built-in speakers: \(onBuiltInSpeakers())")
    exit(0)
}

signal(SIGTERM, SIG_IGN)
let term = DispatchSource.makeSignalSource(signal: SIGTERM, queue: mixer.q)
term.setEventHandler { mixer.flush(delay: 0); exit(0) }
term.resume()

_ = NSApplication.shared
if !CGPreflightScreenCaptureAccess() {
    CGRequestScreenCaptureAccess()
    die("Allow your terminal app in System Settings > Privacy & Security > Screen Recording, "
        + "then quit and reopen it. This permission is how macOS lets it hear the call. No video is kept.")
}
let mic = Mic(), system = System()
let timer = DispatchSource.makeTimerSource(queue: mixer.q)
Task {
    if useMic {
        guard await AVCaptureDevice.requestAccess(for: .audio) else {
            die("Allow your terminal app in System Settings > Privacy & Security > Microphone.")
        }
    }
    do { try await system.start() } catch { die("Could not capture Mac audio: \(error.localizedDescription)") }
    if useMic && !mic.start() { die("Could not start the mic.") }
    if onBuiltInSpeakers() {
        say("Using the speakers, so your mic hears both voices. The echo is removed afterwards, but headphones are more accurate.")
    }
    NotificationCenter.default.addObserver(forName: .AVCaptureDeviceWasDisconnected, object: nil, queue: .main) { _ in
        guard useMic else { return }
        say("\u{7}A mic was disconnected. Switching to the default mic.")
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) { if !mic.start() { say("\u{7}WARNING: no mic is recording.") } }
    }
    timer.schedule(deadline: .now() + 0.25, repeating: 0.25)
    timer.setEventHandler {
        if getppid() == 1 { mixer.flush(delay: 0); exit(0) }   // sesh-recap is gone
        mixer.flush(delay: 1.0)
    }
    timer.resume()
    say("@started")
}
RunLoop.main.run()
