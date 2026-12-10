# Music Studio for iPhone — BLE prototype

This native SwiftUI app is intended to control ESLAB_FINAL using the board's SPBTLE-RF (BlueNRG-MS) module. The app and firmware are prototypes: no real-device BLE connection or iOS build has been verified yet.

## Build the STM32 firmware

1. In STM32CubeIDE, refresh ESLAB_FINAL, close and reopen the project so `.cproject` include paths reload, then Clean and Build.
2. Flash ESLAB_FINAL as usual. The board advertises `MusicStudio` after BLE initialization. It can run without a USB serial connection, but needs a suitable power source.
3. USART1 remains enabled for the existing computer UI. The BLE and serial commands affect the same mode and BPM. Voice UP/DOWN also changes the same BPM and schedules a BLE state notification.

The BLE transport uses SPI3, PA8 reset, PD13 chip select and PE6 IRQ. The code reconfigures SPI3 for 8-bit transfers at 5 MHz. CubeMX's `.ioc` still describes its original SPI settings: do not regenerate and assume BLE settings will be preserved.

## Build and install the iPhone app

1. Install full Xcode with an iOS SDK; Command Line Tools alone do not include the iOS SDK.
2. Open `MusicStudio.xcodeproj` in Xcode. Select the MusicStudio target → Signing & Capabilities, select your Apple development team and change the bundle identifier if necessary.
3. Connect an iPhone, select it as the run destination, build and run. Complete any iOS developer-mode and trust prompts shown by Xcode/iOS. Allow Bluetooth when the app asks.
4. The app scans for `MusicStudio`, connects and subscribes to updates. In Metronome mode change BPM with the slider or +/- buttons and press Start; UP/DOWN speech should update the display. Tuner shows the board's readings. Reconnect scans again; Demo previews controls without a board or microphone.

A physical iPhone is required to test CoreBluetooth and real STM32 interaction. Demo simulates UI state only; it does not listen to audio or play metronome sounds. The board still requires an active-low buzzer attached to D7 to make sound. The app does not currently play clicks.

## BLE contract

- Service: `71A70000-3C31-4E37-A634-3BEED64D2CA1`
- Command (write with response): `71A70001-3C31-4E37-A634-3BEED64D2CA1`
- State (read and notify): `71A70002-3C31-4E37-A634-3BEED64D2CA1`
- Commands are ASCII, up to 20 bytes, without a newline: `MODE TUNER`, `MODE METRONOME`, `MODE BOTH`, `BPM 120`, `START`, `STOP`, `SOUND ON`, `SOUND OFF`, `STATUS`. GATT write completion confirms receipt by the BLE stack, while the state notification reports the board's applied state.
- State version 2 is 20 bytes: version (2), mode (0 tuner, 1 metronome, 2 both), flags (bit 0 running, bit 1 sound enabled, bit 3 beat parity), BPM (uint16 little-endian), tuner status (0 no signal, 1 flat, 2 in tune, 3 sharp, 4 audio error), frequency ×100 (uint32 LE), target ×100 (uint32 LE), cents ×100 (int16 LE), and four ASCII note bytes. The updated apps also parse version 1; older apps need updating for version 2.
- Both mode shares the board microphone between the tuner and speech recognition. Sound from the buzzer can affect pitch and keyword detection; performance still requires on-device testing.

The current prototype allows a nearby BLE client to connect and issue commands without application-level authentication. Use it in a controlled test environment until pairing and access control are implemented.
