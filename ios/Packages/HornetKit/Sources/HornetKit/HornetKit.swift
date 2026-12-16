import SwiftUI

/// The hornet tracker, shared by HivePulse (its Hornets tab) and the Asian Hornet Tracker app.
///
/// One package, two apps: the screens, the view model, the service and the wire types live here
/// once, so a fix lands in both and the two cannot drift apart the way the first standalone copy
/// did. The package knows nothing about HivePulse's account, tours or paywall; what it needs from
/// the host comes through the hooks below.
public enum HornetEnvironment {
    /// How the screens reach the server. The default is a plain public client, which is all the
    /// Hornet Tracker app needs; HivePulse hands in its own so that its requests keep going through
    /// the one `APIClient` (language, mock sessions in UI tests).
    public static var client: HornetHTTPClient = HornetPublicClient()

    /// Draw the nest map as a plain illustration instead of asking MapKit for tiles. Only the store
    /// pictures turn this on: a simulator on a CI runner has no map tiles, and the picture would
    /// show a grid with five dots. Off everywhere else, so no beekeeper ever sees it.
    public static var drawsStaticMap = false

    /// Where "traps near me" looks when set. The store pictures set it: a simulator on a CI runner
    /// has no position and asks for a permission nobody answers, so the list would never open.
    /// `nil` everywhere else, so no beekeeper is ever placed anywhere but where they are.
    public static var fixedLocation: (latitude: Double, longitude: Double)? = nil

    /// What the nest form starts with when set. The store pictures set it, so the report page shows
    /// a form somebody has filled in (a position and a note) and not an empty one with a red
    /// warning, and no keyboard has to come up to type it. `nil` everywhere else: a real report
    /// starts empty, and nothing here can put a position into one.
    public static var formPrefill: (latitude: Double, longitude: Double, notes: String)? = nil

    /// HivePulse amber (`#f59e0b`). Public so the Hornet Tracker app can tint itself with it.
    public static let amber = Color(red: 0xF5 / 255, green: 0x9E / 255, blue: 0x0B / 255)
}

extension Color {
    // The same two tokens as `Color.hpAmber` / `.hpAmberDark` in the app's Theme.swift. A test in
    // the app pins their values; the names differ so that a file that sees both modules never has
    // to say which one it means.
    static let hornetAmber = HornetEnvironment.amber
    static let hornetAmberDark = Color(red: 0xD9 / 255, green: 0x77 / 255, blue: 0x06 / 255)
}

// MARK: - Talking to the server

/// What the hornet screens need from a network client. Every call is public: the tracker takes no
/// account and sends no token.
public protocol HornetHTTPClient {
    func get<T: Decodable>(_ path: String) async throws -> T
    func post<B: Encodable, T: Decodable>(_ path: String, body: B) async throws -> T
    func postVoid<B: Encodable>(_ path: String, body: B) async throws
}

public enum HornetHTTPError: LocalizedError {
    /// A 429. For reporting a photo it means "you already did", which is not a failure.
    case tooManyRequests(String)
    case notFound(String)
    case server(String)
    case network(Error)
    case decoding(Error)

    public var errorDescription: String? {
        switch self {
        case .tooManyRequests(let m), .notFound(let m), .server(let m): return m
        case .network(let e): return e.localizedDescription
        case .decoding(let e): return "Decode error: \(e.localizedDescription)"
        }
    }
}

/// The list endpoints' envelope. HivePulse has its own `PaginatedResponse`; this one has another
/// name so that nothing is ambiguous where both modules are in view.
struct HornetPage<T: Codable>: Codable {
    let items: [T]
    let total: Int
    let page: Int
    let perPage: Int
    let pages: Int

    enum CodingKeys: String, CodingKey {
        case items, total, page, pages
        case perPage = "per_page"
    }
}

// MARK: - Hooks for the host app

/// A host that runs guided tours can point them at a control by name. The default does nothing.
public typealias HornetAnchorApplier = (AnyView, String) -> AnyView

private struct HornetAnchorKey: EnvironmentKey {
    static let defaultValue: HornetAnchorApplier = { view, _ in view }
}

extension EnvironmentValues {
    public var hornetAnchorApplier: HornetAnchorApplier {
        get { self[HornetAnchorKey.self] }
        set { self[HornetAnchorKey.self] = newValue }
    }
}

/// The names HivePulse's tours point at. Pinned against `TourAnchors` by a test in the app.
public enum HornetAnchors {
    public static let trapNew = "trap-new"
    public static let trapName = "trap-name"
    public static let trapRegister = "trap-register"
}

private struct HornetAnchorModifier: ViewModifier {
    let id: String
    @Environment(\.hornetAnchorApplier) private var apply

    func body(content: Content) -> some View {
        apply(AnyView(content), id)
    }
}

extension View {
    func hornetAnchor(_ id: String) -> some View {
        modifier(HornetAnchorModifier(id: id))
    }
}

/// Today as the server wants a day written: the phone's own calendar day, Gregorian whatever the
/// phone is set to. A copy of `DayFormat.today()`, which belongs to the app; a test pins them equal.
enum HornetDay {
    static func today() -> String {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = .current
        calendar.locale = Locale(identifier: "en_US_POSIX")
        let parts = calendar.dateComponents([.year, .month, .day], from: Date())
        return String(format: "%04d-%02d-%02d", parts.year ?? 1970, parts.month ?? 1, parts.day ?? 1)
    }
}
