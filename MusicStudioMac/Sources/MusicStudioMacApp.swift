import SwiftUI

@main
struct MusicStudioMacApp: App {
    @StateObject private var music = MusicBluetooth()
    var body: some Scene {
        WindowGroup("Music Studio") {
            ContentView().environmentObject(music)
                .frame(minWidth: 540, minHeight: 620)
        }
        .windowResizability(.contentMinSize)
    }
}
