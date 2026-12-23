# Music Studio for iPhone — BLE prototype

This native SwiftUI app is intended to control ESLAB_FINAL using the board's SPBTLE-RF (BlueNRG-MS) module. The app and firmware are prototypes: no real-device BLE connection or iOS build has been verified yet.

## Build the STM32 firmware

1. In STM32CubeIDE, refresh ESLAB_FINAL, close and reopen the project so `.cproject` include paths reload, then Clean and Build.
2. Flash ESLAB_FINAL as usual. The board advertises `MusicStudio` after BLE initialization. It can run without a USB serial connection, but needs a suitable power source.
3. USART1 remains enabled for the existing computer UI. The BLE and serial commands affect the same mode and BPM. Voice 「快十拍／慢十拍」 also changes the same BPM and schedules a BLE state notification.

The BLE transport uses SPI3, PA8 reset, PD13 chip select and PE6 IRQ. The code reconfigures SPI3 for 8-bit transfers at 5 MHz. CubeMX's `.ioc` still describes its original SPI settings: do not regenerate and assume BLE settings will be preserved.

## Build and install the iPhone app

1. Install full Xcode with an iOS SDK; Command Line Tools alone do not include the iOS SDK.
2. Open `MusicStudio.xcodeproj` in Xcode. Select the MusicStudio target → Signing & Capabilities, select your Apple development team and change the bundle identifier if necessary.
3. Connect an iPhone, select it as the run destination, build and run. Complete any iOS developer-mode and trust prompts shown by Xcode/iOS. Allow Bluetooth when the app asks.
4. The app scans for `MusicStudio`, connects and subscribes to updates. In Metronome mode change BPM with the slider or +/- buttons and press Start; 「快十拍／慢十拍」 speech should update the display. Tuner shows the board's readings. Reconnect scans again; Demo previews controls without a board or microphone.

A physical iPhone is required to test CoreBluetooth and real STM32 interaction. Demo simulates UI state only; it does not listen to audio or play metronome sounds. The board still requires an active-low buzzer attached to D7 to make sound. The app does not currently play clicks.

## BLE contract

- Service: `71A70000-3C31-4E37-A634-3BEED64D2CA1`
- Command (write with response): `71A70001-3C31-4E37-A634-3BEED64D2CA1`
- State (read and notify): `71A70002-3C31-4E37-A634-3BEED64D2CA1`
- Commands are ASCII, up to 20 bytes, without a newline: `MODE TUNER`, `MODE METRONOME`, `MODE BOTH`, `MODE TRAINING`, `TRAIN`, `TRAIN 3`, `TRAIN 14`, `TRAIN 12`, `MIC`, `THRESH 800`, `BPM 120`, `START`, `STOP`, `SOUND ON`, `SOUND OFF`, `STATUS`. GATT write completion confirms receipt by the BLE stack, while the state notification reports the board's applied state.
- State version 3 remains 20 bytes. Bytes 0–4 are version, mode (0 tuner, 1 metronome, 2 both, 3 training), flags (bit 0 running, bit 1 sound, bit 3 beat), and BPM (uint16 LE). In modes 0–2, bytes 5–19 retain the version 2 tuner fields. In mode 3: byte 5 = pattern (0 offbeat, 1 triplet, 2 horse 1–4, 3 horse 1–2, 4 monitor); byte 6 = count-in (low 7 bits) and active (high bit); byte 7 = 0 no result or 1–4 for PERFECT/GREAT/GOOD/MISS; timing error 10001 indicates an EXTRA; bytes 8–9 = signed timing error ms; 10–11 = cumulative score ×10; 12–13 = combo; 14–15 = total; 16–17 = threshold; 18–19 = maximum combo. For monitor (pattern 4), bytes 8–9 are estimated BPM and 18–19 are peak. On STOP, one summary packet has byte 5 = 0x80, counts for perfect/great/good/miss-or-extra as uint16 at offsets 6, 8, 10, 12, signed mean timing ×10 ms at offset 14, mean absolute error ×10 ms at 16, and standard deviation ×10 ms at 18. All multi-byte values are little-endian. Updated apps parse versions 1–3; older apps need updating for version 3.
- Both mode shares the board microphone between the tuner and speech recognition. Sound from the buzzer can affect pitch and keyword detection; performance still requires on-device testing.

The current prototype allows a nearby BLE client to connect and issue commands without application-level authentication. Use it in a controlled test environment until pairing and access control are implemented.
