import SwiftUI

struct ContentView: View {
    @EnvironmentObject var music: MusicBluetooth
    @State private var tempo = 60.0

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
                    }.disabled(!music.ready)
                    if music.mode != 1 { tunerPanel }
                    if music.mode != 0 { metronomePanel }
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
}
