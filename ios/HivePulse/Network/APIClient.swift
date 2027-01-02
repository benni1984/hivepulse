import Foundation

extension Notification.Name {
    /// The stored session is over: the refresh token was refused, not merely one request. Posted
    /// rather than called, because APIClient knows nothing about view models and is swapped out
    /// wholesale in UI tests.
    static let sessionExpired = Notification.Name("hivepulse.sessionExpired")
}

/// A request that needs a session there no longer is. It travels as `APIError.network`, because
/// every screen, cache and the upload queue already know what to do when the server cannot be
/// reached, and that is what an expired session is to them (#882).
struct SessionExpiredError: LocalizedError {
    var errorDescription: String? { NSLocalizedString("error.unauthorized", comment: "") }
}

enum APIError: LocalizedError {
    /// A 401 on a call that carried a token: it is no longer good, so the session is over.
    case unauthorized
    /// A 401 on a call that carried none -- signing in, registering, an identity token. The
    /// credentials were refused, nothing expired, and the server said why in the app's
    /// language. Telling this apart from `unauthorized` is the whole point: "Session expired.
    /// Please log in again." asks somebody who just typed their password to type it again.
    case invalidCredentials(String)
    case notFound(String)
    case conflict(String)
    /// A 429. For reporting a photo this means "you already did" (#661), not a failure.
    case tooManyRequests(String)
    case validation(String)
    /// Any other 4xx: the server understood and said no, so asking again will not help. Told
    /// apart from `server`, after which it may.
    case rejected(String)
    case server(String)
    case network(Error)
    case decoding(Error)

    var errorDescription: String? {
        switch self {
        case .unauthorized:     return NSLocalizedString("error.unauthorized", comment: "")
        case .invalidCredentials(let m): return m
        case .notFound(let m):  return m
        case .conflict(let m):  return m
        case .tooManyRequests(let m): return m
        case .validation(let m):return m
        case .rejected(let m):  return m
        case .server(let m):    return m
        // No connection is not a fault, and the system's own sentence for it (on a phone without a
        // signal: the host name and "No address associated with hostname") reads like one (#704).
        case .network(let e):
            if e is SessionExpiredError { return e.localizedDescription }
            return isOffline ? NSLocalizedString("offline.notice", comment: "") : e.localizedDescription
        case .decoding(let e):  return "Decode error: \(e.localizedDescription)"
        }
    }
}

final class APIClient {
    static var shared = APIClient()

    /// Injected per build configuration via `API_BASE_URL` in project.yml → Info.plist
    /// (Debug: localhost, Release: production). Falls back to localhost if the
    /// Info.plist key is missing or malformed, matching the previous hardcoded default.
    var baseURL: URL = {
        if let raw = Bundle.main.object(forInfoDictionaryKey: "APIBaseURL") as? String,
           let url = URL(string: raw), !raw.isEmpty, !raw.hasPrefix("$(") {
            return url
        }
        return URL(string: "http://localhost:8000/api/v1")!
    }()

    private let session: URLSession
    private let decoder: JSONDecoder
    private let encoder: JSONEncoder
    private var refreshTask: Task<Void, Error>?

    private init(session: URLSession = .shared) {
        self.session = session
        decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .hivePulseBackend   // backend sends naive UTC with microseconds
        encoder = JSONEncoder()
    }

    #if DEBUG
    static func forUITesting() -> APIClient {
        let config = URLSessionConfiguration.ephemeral
        config.protocolClasses = [MockURLProtocol.self]
        return APIClient(session: URLSession(configuration: config))
    }
    #endif

    // MARK: - Public

    func get<T: Decodable>(_ path: String) async throws -> T {
        try await perform(method: "GET", path: path)
    }

    func post<B: Encodable, T: Decodable>(_ path: String, body: B) async throws -> T {
        try await perform(method: "POST", path: path, bodyData: try encoder.encode(body))
    }

    func put<B: Encodable, T: Decodable>(_ path: String, body: B) async throws -> T {
        try await perform(method: "PUT", path: path, bodyData: try encoder.encode(body))
    }

    /// An edit with `base_version`: a `VERSION_CONFLICT` comes back with what is stored now.
    func putInspection(_ id: String, body: Data) async throws -> InspectionPutResult {
        let (data, status) = try await fetch(method: "PUT", path: "inspections/\(id)", bodyData: body)
        if status == 409,
           let detail = InspectionMerge.object(data)["detail"] as? [String: Any],
           detail["code"] as? String == "VERSION_CONFLICT",
           let current = detail["current"] as? [String: Any] {
            return .conflict(current: InspectionMerge.data(current))
        }
        return .saved(try decode(data, statusCode: status, requiresAuth: true))
    }

    /// A 404 counts as done: gone is what was wanted.
    func deleteIfPresent(_ path: String) async throws {
        let (data, status) = try await fetch(method: "DELETE", path: path)
        if (200..<300).contains(status) || status == 404 { return }
        let _: InspectionOut = try decode(data, statusCode: status, requiresAuth: true)
    }

    func delete(_ path: String) async throws {
        try await performVoid(method: "DELETE", path: path)
    }

    func postNoAuth<B: Encodable, T: Decodable>(_ path: String, body: B) async throws -> T {
        try await perform(method: "POST", path: path, bodyData: try encoder.encode(body), requiresAuth: false)
    }

    func postVoid<B: Encodable>(_ path: String, body: B) async throws {
        try await performVoid(method: "POST", path: path, bodyData: try encoder.encode(body))
    }

    func postVoidNoAuth<B: Encodable>(_ path: String, body: B) async throws {
        try await performVoid(method: "POST", path: path, bodyData: try encoder.encode(body), requiresAuth: false)
    }

    func getNoAuth<T: Decodable>(_ path: String) async throws -> T {
        try await perform(method: "GET", path: path, requiresAuth: false)
    }

    func getRawData(_ path: String) async throws -> Data {
        var req = try buildRequest(method: "GET", path: path, bodyData: nil, requiresAuth: true)
        var (data, resp) = try await execute(req)
        if resp.statusCode == 401 {
            // Same refresh-and-retry as perform(): exports, QR images and PDFs outlive a 30-minute access token
            try await ensureTokenRefreshed()
            req = try buildRequest(method: "GET", path: path, bodyData: nil, requiresAuth: true)
            (data, resp) = try await execute(req)
        }
        if (200..<300).contains(resp.statusCode) { return data }
        let msg = (try? decoder.decode(APIErrorEnvelope.self, from: data))?.message ?? "Request failed"
        throw APIError.server(msg)
    }

    // MARK: - Private

    private func perform<T: Decodable>(
        method: String,
        path: String,
        bodyData: Data? = nil,
        requiresAuth: Bool = true
    ) async throws -> T {
        let (data, status) = try await fetch(method: method, path: path, bodyData: bodyData,
                                             requiresAuth: requiresAuth)
        return try decode(data, statusCode: status, requiresAuth: requiresAuth)
    }

    /// One request, with a renewed access token when the old one ran out.
    private func fetch(
        method: String,
        path: String,
        bodyData: Data? = nil,
        requiresAuth: Bool = true
    ) async throws -> (Data, Int) {
        var req = try buildRequest(method: method, path: path, bodyData: bodyData, requiresAuth: requiresAuth)
        var (data, resp) = try await execute(req)
        if resp.statusCode == 401 && requiresAuth {
            try await ensureTokenRefreshed()
            req = try buildRequest(method: method, path: path, bodyData: bodyData, requiresAuth: true)
            (data, resp) = try await execute(req)
        }
        return (data, resp.statusCode)
    }

    private func performVoid(
        method: String,
        path: String,
        bodyData: Data? = nil,
        requiresAuth: Bool = true
    ) async throws {
        let req = try buildRequest(method: method, path: path, bodyData: bodyData, requiresAuth: requiresAuth)
        let (data, resp) = try await execute(req)
        if !(200..<300).contains(resp.statusCode) {
            let msg = (try? decoder.decode(APIErrorEnvelope.self, from: data))?.message ?? "Request failed"
            throw APIError.server(msg)
        }
    }

    /// Joins base URL and path. `path` may carry a query string ("apiaries?page=1&per_page=50"):
    /// `appendingPathComponent` percent-encodes "?" and "&" into the path, so the backend answered 404
    /// for every list endpoint and the app only showed "Unknown error".
    static func makeURL(base: URL, path: String) -> URL? {
        var prefix = base.absoluteString
        if !prefix.hasSuffix("/") { prefix += "/" }
        return URL(string: prefix + path)
    }

    private func buildRequest(
        method: String,
        path: String,
        bodyData: Data?,
        requiresAuth: Bool
    ) throws -> URLRequest {
        guard let url = Self.makeURL(base: baseURL, path: path) else {
            throw APIError.network(URLError(.badURL))
        }
        var req = URLRequest(url: url)
        req.httpMethod = method
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let lang = Locale.current.language.languageCode?.identifier ?? "en"
        req.setValue(lang, forHTTPHeaderField: "Accept-Language")
        if let bodyData { req.httpBody = bodyData }
        if requiresAuth {
            guard let token = KeychainService.shared.accessToken else {
                if KeychainService.shared.sessionExpired { throw APIError.network(SessionExpiredError()) }
                throw APIError.unauthorized
            }
            req.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }
        return req
    }

    private func execute(_ request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        // Noted for the sync, which must not replace the local copy with a reading that may
        // lack what this request creates.
        let changes = WriteTracker.isChange(request)
        if changes { WriteTracker.shared.begin() }
        defer { if changes { WriteTracker.shared.end() } }
        do {
            let (data, response) = try await session.data(for: request)
            guard let http = response as? HTTPURLResponse else { throw APIError.network(URLError(.badServerResponse)) }
            return (data, http)
        } catch let error as APIError {
            throw error
        } catch {
            throw APIError.network(error)
        }
    }

    private func decode<T: Decodable>(_ data: Data, statusCode: Int, requiresAuth: Bool) throws -> T {
        if (200..<300).contains(statusCode) {
            do { return try decoder.decode(T.self, from: data) }
            catch { throw APIError.decoding(error) }
        }
        let msg = (try? decoder.decode(APIErrorEnvelope.self, from: data))?.message ?? "Unknown error"
        switch statusCode {
        // The message was decoded above and used to be thrown away here, so every refused
        // sign-in read "Session expired" -- see the two cases on `APIError`.
        case 401 where requiresAuth: throw APIError.unauthorized
        case 401: throw APIError.invalidCredentials(msg)
        case 404: throw APIError.notFound(msg)
        case 409: throw APIError.conflict(msg)
        case 429: throw APIError.tooManyRequests(msg)
        case 422: throw APIError.validation(msg)
        case 408: throw APIError.server(msg)
        case 400..<500: throw APIError.rejected(msg)
        default:  throw APIError.server(msg)
        }
    }

    /// Drops the refused tokens and says so once, so that the screen can offer to sign in. A
    /// request that finishes after a sign-out ends nothing: there is no session to end.
    private static func endSession() -> APIError {
        let keychain = KeychainService.shared
        if !keychain.sessionExpired {
            guard keychain.accessToken != nil || keychain.refreshToken != nil else { return .unauthorized }
            keychain.expire()
            NotificationCenter.default.post(name: .sessionExpired, object: nil)
        }
        return .network(SessionExpiredError())
    }

    private func ensureTokenRefreshed() async throws {
        if let existing = refreshTask {
            return try await existing.value
        }
        let task = Task<Void, Error> {
            defer { self.refreshTask = nil }
            guard let refresh = KeychainService.shared.refreshToken else { throw Self.endSession() }
            let body = RefreshRequest(refreshToken: refresh)
            do {
                let resp: AccessTokenResponse = try await postNoAuth("auth/refresh", body: body)
                KeychainService.shared.accessToken = resp.accessToken
            } catch APIError.invalidCredentials {
                // This call carries no Authorization header, so `decode` reads its 401 the way it
                // reads a refused sign-in and hands back the server's sentence about tokens. It is
                // the one request where that is wrong: nobody typed anything, the stored session
                // simply ran out, and the user is shown "Could not validate credentials" with no
                // idea what to do about it (#467).
                throw Self.endSession()
            }
            // Every other failure leaves the session alone. At the apiary there is usually no
            // signal, and being offline must never sign a beekeeper out.
        }
        refreshTask = task
        try await task.value
    }
}
