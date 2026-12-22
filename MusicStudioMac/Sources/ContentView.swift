import SwiftUI

struct ContentView: View {
    @EnvironmentObject var music: MusicBluetooth
    @State private var tempo = 60.0
    @State private var showRhythmGuide = true

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 18) {
                    HStack {
                        Circle().fill(music.ready ? .green : .orange).frame(width: 9, height: 9)
                        Text(music.connection).font(.footnote)
                        Spacer()
                        Button("重新掃描") { music.scan() }
                        Button("無板示範") { music.useDemo() }
                    }
                    HStack(spacing: 8) {
                        modeButton("Tuner", 0, "MODE TUNER")
                        modeButton("Metronome", 1, "MODE METRONOME")
                        modeButton("Both", 2, "MODE BOTH")
                        modeButton("Training", 3, "MODE TRAINING")
                    }.disabled(!music.ready)
                    if music.mode == 0 || music.mode == 2 { tunerPanel }
                    if music.mode == 1 || music.mode == 2 { metronomePanel }
                    if music.mode == 3 { trainingPanel }
                }.padding(24).frame(maxWidth: 700)
            }.navigationTitle("Music Studio")
        }
    }

    private func modeButton(_ title: String, _ mode: Int, _ command: String) -> some View {
        Button(title) { music.send(command) }
            .buttonStyle(.borderedProminent).tint(music.mode == mode ? .teal : .gray)
    }

    private var tunerPanel: some View {
        VStack(spacing: 10) {
            Text("TUNER").font(.headline).foregroundStyle(.teal)
            Text(music.note).font(.system(size: music.mode == 2 ? 56 : 88, weight: .bold, design: .rounded))
            Text(music.frequency > 0 ? String(format: "%.1f Hz  ·  %+.1f cents", music.frequency, music.cents) : music.tunerStatus).foregroundStyle(.secondary)
            GeometryReader { geo in
                ZStack(alignment: .leading) {
                    Capsule().fill(.gray.opacity(0.3)).frame(height: 5)
                    Circle().fill(.teal).frame(width: 16).offset(x: max(0, min(geo.size.width - 16, (geo.size.width - 16) * CGFloat((music.cents + 50) / 100))))
                }.frame(maxHeight: .infinity)
            }.frame(height: 22)
            HStack { Text("−50"); Spacer(); Text("0"); Spacer(); Text("+50") }.font(.caption).foregroundStyle(.secondary)
            Text(music.tunerStatus).font(.headline)
        }.padding(16).frame(maxWidth: .infinity).background(.gray.opacity(0.08), in: RoundedRectangle(cornerRadius: 16))
    }

    private var metronomePanel: some View {
        VStack(spacing: 12) {
            HStack {
                Text("METRONOME").font(.headline).foregroundStyle(.teal)
                Spacer()
                Button(music.soundEnabled == nil ? "Sound unavailable" : (music.soundEnabled! ? "Sound: ON" : "Sound: OFF")) {
                    music.send(music.soundEnabled == true ? "SOUND OFF" : "SOUND ON")
                }.disabled(!music.ready || music.soundEnabled == nil)
            }
            HStack(alignment: .center, spacing: 14) {
                Text("\(music.bpm)").font(.system(size: music.mode == 2 ? 48 : 76, weight: .bold, design: .rounded))
                Text("BPM").foregroundStyle(.secondary)
                Circle().fill(music.running && music.beat % 2 == 1 ? Color.teal : Color.gray.opacity(0.3)).frame(width: 22, height: 22)
            }
            Slider(value: $tempo, in: 40...240, step: 1) { editing in
                if !editing { music.send("BPM \(Int(tempo))") }
            }.disabled(!music.ready)
                .onAppear { tempo = Double(music.bpm) }
                .onChange(of: music.bpm) { tempo = Double($0) }
            HStack(spacing: 10) {
                Button("−10") { music.send("BPM \(max(40, music.bpm - 10))") }
                Button("−1") { music.send("BPM \(max(40, music.bpm - 1))") }
                Button(music.running ? "Stop" : "Start") { music.send(music.running ? "STOP" : "START") }.buttonStyle(.borderedProminent).tint(.teal)
                Button("+1") { music.send("BPM \(min(240, music.bpm + 1))") }
                Button("+10") { music.send("BPM \(min(240, music.bpm + 10))") }
            }.disabled(!music.ready)
            Text("對 STM32 說 UP / DOWN 調整速度（每次 10 BPM）").font(.footnote).foregroundStyle(.secondary)
        }.padding(16).frame(maxWidth: .infinity).background(.gray.opacity(0.08), in: RoundedRectangle(cornerRadius: 16))
    }
    private func trainingRank(_ score: Double) -> String {
        if score >= 100 { return "SS" }; if score >= 95 { return "S" }
        if score >= 90 { return "A" }; if score >= 80 { return "B" }
        if score >= 70 { return "C" }; if score >= 60 { return "D" }; return "F"
    }

    private var trainingPanel: some View {
        VStack(spacing: 14) {
            HStack {
                Text("RHYTHM TRAINING").font(.headline).foregroundStyle(.teal)
                Spacer()
                Button(music.soundEnabled == true ? "Sound: ON" : "Sound: OFF") {
                    music.send(music.soundEnabled == true ? "SOUND OFF" : "SOUND ON")
                }.disabled(!music.ready || music.soundEnabled == nil)
            }
            Text("\(music.bpm) BPM").font(.system(size: 34, weight: .bold, design: .rounded))
            HStack(spacing: 8) {
                Button("−10") { music.send("BPM \(max(40, music.bpm - 10))") }
                Button("−1") { music.send("BPM \(max(40, music.bpm - 1))") }
                Button("+1") { music.send("BPM \(min(240, music.bpm + 1))") }
                Button("+10") { music.send("BPM \(min(240, music.bpm + 10))") }
            }.disabled(!music.ready || music.running)
            Toggle("節拍引導", isOn: $showRhythmGuide)
            if showRhythmGuide && music.trainingPattern != 4 {
                RhythmGuide(bpm: music.bpm, pattern: music.trainingPattern, running: music.running,
                            active: music.trainingActive, lastBeatAt: music.lastTrainingBeatAt)
            }
            Text("選擇節奏開始，先安靜聽四拍預備").font(.footnote).foregroundStyle(.secondary)
            VStack(spacing: 8) {
                HStack { Button("Offbeat") { music.send("TRAIN") }; Button("Triplet") { music.send("TRAIN 3") } }
                HStack { Button("Horse 1–4") { music.send("TRAIN 14") }; Button("Horse 1–2") { music.send("TRAIN 12") } }
            }.disabled(!music.ready)
            HStack {
                Button("麥克風測試") { music.send("MIC") }
                Button("停止") { music.send("STOP") }.buttonStyle(.borderedProminent).tint(.teal)
                Spacer()
                Text("門檻 \(music.trainingThreshold)")
                Button("−") { music.send("THRESH \(max(10, music.trainingThreshold - 100))") }
                Button("+") { music.send("THRESH \(min(30000, music.trainingThreshold + 100))") }
            }.disabled(!music.ready)
            if music.trainingPattern == 4 {
                Text("麥克風峰值 \(music.trainingPeak)  ·  拍手速度 \(music.trainingEstimatedBPM) BPM")
            } else {
                Text(!music.running ? "已停止" : (music.trainingActive ? "GO · 按節奏拍手" : "預備 \(music.trainingReady) / 4"))
                if music.trainingRating > 0 {
                    Text(music.trainingRating == 4 && music.trainingError == 10001 ? "EXTRA" : ["", "PERFECT", "GREAT", "GOOD", "MISS"][min(4, music.trainingRating)])
                        .font(.title2.bold()).foregroundStyle(.teal)
                    if music.trainingRating != 4 { Text("時間偏差 \(music.trainingError) ms") }
                    Text(String(format: "%.1f / 100  ·  Combo %d  ·  %d 次", music.trainingScore, music.trainingCombo, music.trainingTotal))
                    Text("Rank \(trainingRank(music.trainingScore))  ·  Max combo \(music.trainingMaxCombo)").font(.footnote).foregroundStyle(.secondary)
                    if !music.running && !music.trainingSummary.isEmpty {
                        Text(music.trainingSummary).font(.footnote).foregroundStyle(.secondary).multilineTextAlignment(.center)
                    }
                }
            }
            Text("訓練使用板載麥克風；選擇其他模式可返回調音或節拍器。").font(.footnote).foregroundStyle(.secondary)
        }.padding(16).frame(maxWidth: .infinity).background(.gray.opacity(0.08), in: RoundedRectangle(cornerRadius: 16))
    }

}

/// A visual guide anchored to received beat events; timing is not used for scoring.
struct RhythmGuide: View {
    let bpm: Int
    let pattern: Int
    let running: Bool
    let active: Bool
    let lastBeatAt: TimeInterval?

    private var markers: [(fraction: Double, label: String, target: Bool)] {
        switch pattern {
        case 1: return [(0, "拍", false), (1.0 / 3.0, "2", true), (2.0 / 3.0, "3", true)]
        case 2: return [(0, "1", true), (0.75, "4", true)]
        case 3: return [(0, "1", true), (0.25, "2", true)]
        default: return [(0, "拍", false), (0.5, "&", true)]
        }
    }

    private var patternText: String {
        switch pattern {
        case 1: return "三連音：每拍的第 2、3 等分拍手"
        case 2: return "Horse 1–4：第一、第四個十六分音符拍手"
        case 3: return "Horse 1–2：第一、第二個十六分音符拍手"
        default: return "Offbeat：在每兩次節拍聲的中間拍手"
        }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(patternText).font(.footnote).foregroundStyle(.secondary)
            TimelineView(.animation(minimumInterval: 1.0 / 30.0, paused: !running)) { _ in
                let elapsed = lastBeatAt.map { ProcessInfo.processInfo.systemUptime - $0 }
                let duration = 60.0 / Double(max(40, bpm))
                let valid = running && elapsed != nil && elapsed! >= 0 && elapsed! <= duration * 1.5
                let phase = valid ? min(1, max(0, elapsed! / duration)) : 0
                Canvas { context, size in
                    let left: CGFloat = 22, right = max(23, size.width - 22), y: CGFloat = 24
                    let x = { (fraction: Double) in left + CGFloat(fraction) * (right - left) }
                    var line = Path(); line.move(to: CGPoint(x: left, y: y)); line.addLine(to: CGPoint(x: right, y: y))
                    context.stroke(line, with: .color(.gray.opacity(0.3)), style: StrokeStyle(lineWidth: 5, lineCap: .round))
                    for marker in markers {
                        let location = CGPoint(x: x(marker.fraction), y: y)
                        let targetColor = marker.target ? Color.teal.opacity(active ? 1 : 0.45) : Color.gray.opacity(0.55)
                        let rect = CGRect(x: location.x - 5, y: location.y - 5, width: 10, height: 10)
                        context.fill(Path(ellipseIn: rect), with: .color(targetColor))
                        context.draw(Text(marker.label).font(.caption.bold()).foregroundColor(targetColor), at: CGPoint(x: location.x, y: 49))
                    }
                    if valid {
                        let head = CGRect(x: x(phase) - 9, y: y - 9, width: 18, height: 18)
                        context.fill(Path(ellipseIn: head), with: .color(.teal))
                    }
                }.frame(height: 62)
                .accessibilityLabel(valid ? "節拍進行中" : (running ? "等待第一拍" : "節拍已停止"))
            }
            Text(running && !active ? "預備拍：先安靜聽節拍" : "青綠點是拍手目標，圓點跟隨節拍；畫面顯示可能略有延遲")
                .font(.caption).foregroundStyle(.secondary)
        }.padding(12).background(.teal.opacity(0.06), in: RoundedRectangle(cornerRadius: 12))
    }
}
