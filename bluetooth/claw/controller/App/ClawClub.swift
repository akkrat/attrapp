import SwiftUI

@main
struct ClawClub: App {
    @StateObject private var pad = Controller()
    var body: some Scene {
        WindowGroup {
            Console(pad: pad)
                #if os(macOS)
                .frame(width: 390, height: 760)
                #endif
        }
        #if os(macOS)
        .windowResizability(.contentSize)
        #endif
    }
}
