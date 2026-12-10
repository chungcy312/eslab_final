import SwiftUI

struct ContentView: View {
    @EnvironmentObject var music: MusicBluetooth
    @State private var tempo = 60.0
    var body: some View {
        NavigationStack {
            VStack(spacing: 24) {
                HStack { Circle().fill(music.ready ? .green : .orange).frame(width: 9, height: 9); Text(music.connection).font(.footnote); Spacer() }
                HStack { Button("Reconnect") { music.scan() }; Spacer(); Button("Demo") { music.useDemo() } }.font(.footnote)
                HStack(spacing: 12) {
                    Button("Tuner") { music.send("MODE TUNER") }.buttonStyle(.borderedProminent).tint(music.mode == 0 ? .teal : .gray)
                    Button("Metronome") { music.send("MODE METRONOME") }.buttonStyle(.borderedProminent).tint(music.mode == 1 ? .teal : .gray)
                }.disabled(!music.ready)
                Spacer()
                if music.mode == 0 {
                    Text("TUNER").font(.headline).foregroundStyle(.teal)
                    Text(music.note).font(.system(size: 96, weight: .bold, design: .rounded))
                    Text(music.frequency > 0 ? String(format: "%.1f Hz  ·  %+.1f cents", music.frequency, music.cents) : music.tunerStatus).foregroundStyle(.secondary)
                    GeometryReader { geo in
                        ZStack(alignment: .leading) {
                            Capsule().fill(.gray.opacity(0.3)).frame(height: 5)
                            Circle().fill(.teal).frame(width: 16).offset(x: max(0, min(geo.size.width-16, (geo.size.width-16) * CGFloat((music.cents+50)/100))))
                        }.frame(maxHeight: .infinity)
                    }.frame(height: 25)
                    HStack { Text("−50"); Spacer(); Text("0"); Spacer(); Text("+50") }.font(.caption).foregroundStyle(.secondary)
                    Text(music.tunerStatus).font(.headline)
                } else {
                    Text("METRONOME").font(.headline).foregroundStyle(.teal)
                    Button(music.soundEnabled == nil ? "Sound unavailable" : (music.soundEnabled! ? "Sound: ON" : "Sound: OFF")) {
                        music.send(music.soundEnabled == true ? "SOUND OFF" : "SOUND ON")
                    }.disabled(!music.ready || music.soundEnabled == nil)
                    Text("\(music.bpm)").font(.system(size: 96, weight: .bold, design: .rounded))
                    Text("BPM").foregroundStyle(.secondary)
                    Circle().fill(music.running && music.beat % 2 == 1 ? Color.teal : Color.gray.opacity(0.3)).frame(width: 24, height: 24)
                    Slider(value: $tempo, in: 40...240, step: 1) { editing in
                        if !editing { music.send("BPM \(Int(tempo))") }
                    }.disabled(!music.ready)
                    .onAppear { tempo = Double(music.bpm) }
                    .onChange(of: music.bpm) { tempo = Double($0) }
                    HStack(spacing: 12) {
                        Button("−10") { music.send("BPM \(max(40, music.bpm - 10))") }
                        Button("−1") { music.send("BPM \(max(40, music.bpm - 1))") }
                        Button(music.running ? "Stop" : "Start") { music.send(music.running ? "STOP" : "START") }.buttonStyle(.borderedProminent).tint(.teal)
                        Button("+1") { music.send("BPM \(min(240, music.bpm + 1))") }
                        Button("+10") { music.send("BPM \(min(240, music.bpm + 10))") }
                    }.disabled(!music.ready)
                    Text("Say UP or DOWN to adjust by 10 BPM").font(.footnote).foregroundStyle(.secondary)
                }
                Spacer()
            }.padding(24).navigationTitle("Music Studio")
        }
    }
}
