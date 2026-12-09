import SwiftUI

@main
struct MusicStudioApp: App {
    @StateObject private var bluetooth = MusicBluetooth()
    var body: some Scene {
        WindowGroup { ContentView().environmentObject(bluetooth) }
    }
}
