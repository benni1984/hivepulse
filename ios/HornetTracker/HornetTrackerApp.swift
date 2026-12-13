import HornetKit
import SwiftUI

/// The Asian Hornet Tracker: the hornet tab of HivePulse as an app of its own, for people who keep
/// no bees and want no account. Everything it shows is the `HornetKit` package; this file only
/// starts it. HivePulse mounts the same `HornetView` as one of its tabs.
@main
struct HornetTrackerApp: App {
    init() {
        // Fixed answers for the store screenshots; a no-op in every other launch.
        StoreMock.installIfRequested()
    }

    var body: some Scene {
        WindowGroup {
            HornetView()
                .tint(HornetEnvironment.amber)
        }
    }
}
