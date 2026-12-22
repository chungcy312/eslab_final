import Foundation
import CoreBluetooth

final class MusicBluetooth: NSObject, ObservableObject, CBCentralManagerDelegate, CBPeripheralDelegate {
    private let serviceID = CBUUID(string: "71A70000-3C31-4E37-A634-3BEED64D2CA1")
    private let commandID = CBUUID(string: "71A70001-3C31-4E37-A634-3BEED64D2CA1")
    private let stateID = CBUUID(string: "71A70002-3C31-4E37-A634-3BEED64D2CA1")
    private var central: CBCentralManager!
    private var peripheral: CBPeripheral?
    private var commandCharacteristic: CBCharacteristic?
    private var queue: [String] = []
    private var writing = false
    private var demo = false
    private var demoTimer: Timer?
    @Published var connection = "Bluetooth starting…"
    @Published var ready = false
    @Published var mode = 0
    @Published var running = false
    @Published var soundEnabled: Bool? = nil
    @Published var bpm = 60
    @Published var beat = 0
    @Published var lastTrainingBeatAt: TimeInterval? = nil
    @Published var note = "—"
    @Published var frequency = 0.0
    @Published var target = 0.0
    @Published var cents = 0.0
    @Published var tunerStatus = "Waiting for sound"
    @Published var trainingPattern = 0
    @Published var trainingReady = 0
    @Published var trainingActive = false
    @Published var trainingRating = 0
    @Published var trainingError = 0
    @Published var trainingScore = 0.0
    @Published var trainingCombo = 0
    @Published var trainingMaxCombo = 0
    @Published var trainingTotal = 0
    @Published var trainingThreshold = 800
    @Published var trainingPeak = 0
    @Published var trainingEstimatedBPM = 0
    @Published var trainingSummary = ""

    override init() { super.init(); central = CBCentralManager(delegate: self, queue: .main) }
    func centralManagerDidUpdateState(_ central: CBCentralManager) {
        guard !demo else { return }
        if central.state == .poweredOn { scan() }
        else { ready = false; connection = "Turn on Bluetooth and allow access" }
    }
    func scan() {
        guard central.state == .poweredOn else { return }
        if let p = peripheral { central.cancelPeripheralConnection(p); peripheral = nil }
        commandCharacteristic = nil; queue.removeAll(); writing = false
        demoTimer?.invalidate(); demoTimer = nil
        demo = false; ready = false; connection = "Searching for MusicStudio…"
        central.scanForPeripherals(withServices: nil, options: nil)
    }
    func useDemo() {
        central.stopScan()
        if let p = peripheral { central.cancelPeripheralConnection(p) }
        peripheral = nil; commandCharacteristic = nil; queue.removeAll(); writing = false
        demo = true; ready = true; connection = "Demo · no STM32"
        mode = 0; running = false; soundEnabled = true; bpm = 60; note = "A4"; frequency = 440.8; target = 440; cents = 3; tunerStatus = "IN TUNE"
    }
    func centralManager(_ central: CBCentralManager, didDiscover peripheral: CBPeripheral, advertisementData: [String: Any], rssi RSSI: NSNumber) {
        guard !demo, (advertisementData[CBAdvertisementDataLocalNameKey] as? String ?? peripheral.name) == "MusicStudio" else { return }
        central.stopScan(); self.peripheral = peripheral; peripheral.delegate = self
        connection = "Connecting…"; central.connect(peripheral)
    }
    func centralManager(_ central: CBCentralManager, didConnect peripheral: CBPeripheral) {
        connection = "Discovering services…"; peripheral.discoverServices([serviceID])
    }
    func centralManager(_ central: CBCentralManager, didFailToConnect peripheral: CBPeripheral, error: Error?) { if !demo { connection = "Connection failed"; ready = false } }
    func centralManager(_ central: CBCentralManager, didDisconnectPeripheral peripheral: CBPeripheral, error: Error?) {
        guard !demo, self.peripheral === peripheral else { return }; self.peripheral = nil; ready = false; writing = false; queue.removeAll(); commandCharacteristic = nil; connection = "Disconnected · reconnecting"; scan()
    }
    func peripheral(_ peripheral: CBPeripheral, didDiscoverServices error: Error?) {
        guard error == nil, let service = peripheral.services?.first(where: { $0.uuid == serviceID }) else { connection = "Service unavailable"; return }
        peripheral.discoverCharacteristics([commandID, stateID], for: service)
    }
    func peripheral(_ peripheral: CBPeripheral, didDiscoverCharacteristicsFor service: CBService, error: Error?) {
        guard error == nil, let chars = service.characteristics, let cmd = chars.first(where: {$0.uuid == commandID}), let status = chars.first(where: {$0.uuid == stateID}) else { connection = "Characteristics unavailable"; return }
        commandCharacteristic = cmd; peripheral.setNotifyValue(true, for: status); peripheral.readValue(for: status)
        ready = true; connection = "Connected · MusicStudio"; send("STATUS")
    }
    func peripheral(_ peripheral: CBPeripheral, didUpdateNotificationStateFor characteristic: CBCharacteristic, error: Error?) {
        if error != nil || !characteristic.isNotifying { ready = false; connection = "Cannot subscribe to updates" }
    }
    func peripheral(_ peripheral: CBPeripheral, didUpdateValueFor characteristic: CBCharacteristic, error: Error?) {
        guard characteristic.uuid == stateID, error == nil, let value = characteristic.value, value.count == 20 else { return }
        let b = [UInt8](value); guard b[0] == 1 || b[0] == 2 || b[0] == 3 else { return }
        func u32(_ i: Int) -> UInt32 { UInt32(b[i]) | UInt32(b[i+1]) << 8 | UInt32(b[i+2]) << 16 | UInt32(b[i+3]) << 24 }
        let previousMode = mode, previousBeat = beat, previousBPM = bpm, wasRunning = running
        mode = Int(b[1]); bpm = Int(b[3]) | (Int(b[4]) << 8)
        if b[0] >= 2 {
            running = (b[2] & 1) != 0; soundEnabled = (b[2] & 2) != 0; beat = Int((b[2] >> 3) & 1)
        } else {
            running = b[2] != 0
            if mode == 1 { beat = Int(b[16]); soundEnabled = (b[17] & 0x80) != 0 ? (b[17] & 1) != 0 : nil }
        }
        if mode != 3 || !running || previousMode != 3 || !wasRunning || previousBPM != bpm {
            lastTrainingBeatAt = nil
        } else if beat != previousBeat {
            lastTrainingBeatAt = ProcessInfo.processInfo.systemUptime
        }
        if b[0] == 3 && mode == 3 {
            func u16(_ i: Int) -> Int { Int(b[i]) | (Int(b[i + 1]) << 8) }
            if (b[5] & 0x80) != 0 {
                let counts = [u16(6), u16(8), u16(10), u16(12)]
                let mean = Double(Int16(bitPattern: UInt16(u16(14)))) / 10
                let absError = Double(u16(16)) / 10
                let sd = Double(u16(18)) / 10
                let countsText = String(format: "PERFECT %d  ·  GREAT %d  ·  GOOD %d  ·  MISS / EXTRA %d", counts[0], counts[1], counts[2], counts[3])
                trainingSummary = counts[0] + counts[1] + counts[2] == 0 ? countsText + "\n沒有偵測到拍手，請檢查麥克風與門檻。" : countsText + String(format: "\n平均偏差 %+.1f ms  ·  平均絕對誤差 %.1f ms  ·  標準差 %.1f ms", mean, absError, sd)
                return
            }
            trainingPattern = Int(b[5]); trainingReady = Int(b[6] & 0x7f); trainingRating = Int(b[7])
            trainingError = Int(Int16(bitPattern: UInt16(u16(8))))
            trainingScore = Double(u16(10)) / 10; trainingCombo = u16(12); trainingTotal = u16(14)
            if running && trainingTotal == 0 { trainingSummary = "" }
            trainingThreshold = u16(16)
            trainingActive = trainingPattern != 4 && (b[6] & 0x80) != 0
            trainingMaxCombo = trainingPattern != 4 ? u16(18) : 0
            trainingPeak = trainingPattern == 4 ? u16(18) : 0
            trainingEstimatedBPM = trainingPattern == 4 ? u16(8) : 0
            return
        }
        frequency = Double(u32(6))/100; target = Double(u32(10))/100
        cents = Double(Int16(bitPattern: UInt16(b[14]) | (UInt16(b[15]) << 8)))/100
        note = String(bytes: b[16..<20].prefix { $0 != 0 }, encoding: .utf8) ?? "—"
        if note.isEmpty { note = "—" }
        tunerStatus = ["Waiting for sound", "FLAT", "IN TUNE", "SHARP", "Audio error"][min(Int(b[5]),4)]
    }
    private func updateDemoTimer() {
        demoTimer?.invalidate()
        demoTimer = nil
        guard demo && mode != 0 && running else { return }
        demoTimer = Timer.scheduledTimer(withTimeInterval: 60.0 / Double(bpm), repeats: true) { [weak self] _ in
            guard let self else { return }
            self.beat = (self.beat + 1) % 256
            if self.mode == 3 {
                self.lastTrainingBeatAt = ProcessInfo.processInfo.systemUptime
                if self.trainingReady < 4 { self.trainingReady += 1 }
                else { self.trainingActive = true }
            }
        }
    }
    func send(_ command: String) {
        guard ready else { return }
        if command == "TRAIN" || command == "TRAIN 3" || command == "TRAIN 14" || command == "TRAIN 12" {
            lastTrainingBeatAt = nil
        }
        if demo {
            if command == "MODE TUNER" { mode = 0; running = false }
            else if command == "MODE METRONOME" { if mode == 0 { running = false }; mode = 1 }
            else if command == "MODE BOTH" { if mode == 0 { running = false }; mode = 2 }
            else if command == "MODE TRAINING" { mode = 3; running = false }
            else if command == "MIC" { mode = 3; running = false; trainingPattern = 4; trainingReady = 0 }
            else if command == "TRAIN" || command == "TRAIN 3" || command == "TRAIN 14" || command == "TRAIN 12" {
                mode = 3; running = true; trainingReady = 0; trainingActive = false; trainingRating = 0; trainingTotal = 0; trainingCombo = 0; trainingSummary = ""
                trainingPattern = command == "TRAIN" ? 0 : command == "TRAIN 3" ? 1 : command == "TRAIN 14" ? 2 : 3
            }
            else if command.hasPrefix("THRESH "), let n = Int(command.dropFirst(7)) { trainingThreshold = max(10,min(30000,n)) }
            else if command == "START" { running = true }
            else if command == "STOP" { running = false; lastTrainingBeatAt = nil }
            else if command == "SOUND ON" { soundEnabled = true }
            else if command == "SOUND OFF" { soundEnabled = false }
            else if command.hasPrefix("BPM "), let n = Int(command.dropFirst(4)) { bpm = max(40,min(240,n)) }
            updateDemoTimer()
            return
        }
        queue.append(command); sendNext()
    }
    private func sendNext() {
        guard !writing, !queue.isEmpty, let p = peripheral, let c = commandCharacteristic else { return }
        writing = true; p.writeValue(Data(queue.removeFirst().utf8), for: c, type: .withResponse)
    }
    func peripheral(_ peripheral: CBPeripheral, didWriteValueFor characteristic: CBCharacteristic, error: Error?) {
        writing = false
        if let error = error { connection = "Write failed: \(error.localizedDescription)" }
        sendNext()
    }
}
