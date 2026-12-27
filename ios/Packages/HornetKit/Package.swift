// swift-tools-version: 5.9
import PackageDescription

// The hornet tracker, once, for both apps (HivePulse and the Asian Hornet Tracker).
// No dependencies on purpose: this is what keeps the standalone app small.
let package = Package(
    name: "HornetKit",
    platforms: [.iOS(.v17)],
    products: [.library(name: "HornetKit", targets: ["HornetKit"])],
    targets: [
        .target(name: "HornetKit"),
        .testTarget(name: "HornetKitTests", dependencies: ["HornetKit"]),
    ]
)
