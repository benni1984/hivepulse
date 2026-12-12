import HornetKit
import SwiftUI

/// What the hornet tracker (a package, shared with the Asian Hornet Tracker app) needs from
/// HivePulse: a way to reach the server and a way to point a tour at one of its controls.

/// The tracker's requests go through the one `APIClient`, as they did before the package: same
/// base URL, same language header, and the mock session the UI tests swap in for it. Read at call
/// time, because `APIClient.shared` is replaced when a test launches the app.
struct HivePulseHornetClient: HornetHTTPClient {
    func get<T: Decodable>(_ path: String) async throws -> T {
        do { return try await APIClient.shared.getNoAuth(path) }
        catch let error as APIError { throw Self.translated(error) }
    }

    func post<B: Encodable, T: Decodable>(_ path: String, body: B) async throws -> T {
        do { return try await APIClient.shared.postNoAuth(path, body: body) }
        catch let error as APIError { throw Self.translated(error) }
    }

    func postVoid<B: Encodable>(_ path: String, body: B) async throws {
        do { try await APIClient.shared.postVoidNoAuth(path, body: body) }
        catch let error as APIError { throw Self.translated(error) }
    }

    /// Only the 429 needs a face of its own (reporting a photo twice is not an error). Everything
    /// else is passed on as it was, so the messages on screen do not change.
    private static func translated(_ error: APIError) -> Error {
        if case .tooManyRequests(let message) = error { return HornetHTTPError.tooManyRequests(message) }
        return error
    }
}

/// Points the tour engine at a control inside the tracker.
let hornetTourAnchorApplier: HornetAnchorApplier = { view, id in
    AnyView(view.tourAnchor(id))
}
