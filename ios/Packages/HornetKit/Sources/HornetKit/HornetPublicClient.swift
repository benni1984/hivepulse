import Foundation

/// A client with no account: GET and POST against the public hornet endpoints, nothing more.
///
/// The Asian Hornet Tracker app uses it as it is. Reads the server from `APIBaseURL` in Info.plist,
/// the key HivePulse's own client reads, so both apps are pointed by the same build setting.
public final class HornetPublicClient: HornetHTTPClient {
    private let baseURL: URL
    private let session: URLSession
    private let decoder: JSONDecoder
    private let encoder = JSONEncoder()

    public init(baseURL: URL? = nil, session: URLSession = .shared) {
        if let baseURL {
            self.baseURL = baseURL
        } else if let raw = Bundle.main.object(forInfoDictionaryKey: "APIBaseURL") as? String,
                  let url = URL(string: raw) {
            self.baseURL = url
        } else {
            self.baseURL = URL(string: "https://hivepulse.multihead.de/api/v1")!
        }
        self.session = session
        decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .hornetBackend
    }

    public func get<T: Decodable>(_ path: String) async throws -> T {
        let (data, status) = try await send("GET", path, body: nil)
        return try decode(data, status)
    }

    public func post<B: Encodable, T: Decodable>(_ path: String, body: B) async throws -> T {
        let (data, status) = try await send("POST", path, body: try encoder.encode(body))
        return try decode(data, status)
    }

    public func postVoid<B: Encodable>(_ path: String, body: B) async throws {
        let (data, status) = try await send("POST", path, body: try encoder.encode(body))
        guard (200..<300).contains(status) else { throw error(data, status) }
    }

    /// `path` may carry a query string, which `appendingPathComponent` would percent-encode into
    /// the path: the first copy of this app asked for `hornets/sightings%3Fpage=1` and got a 404.
    static func makeURL(base: URL, path: String) -> URL? {
        var prefix = base.absoluteString
        if !prefix.hasSuffix("/") { prefix += "/" }
        return URL(string: prefix + path)
    }

    private func send(_ method: String, _ path: String, body: Data?) async throws -> (Data, Int) {
        guard let url = Self.makeURL(base: baseURL, path: path) else {
            throw HornetHTTPError.network(URLError(.badURL))
        }
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue(Locale.current.language.languageCode?.identifier ?? "en",
                         forHTTPHeaderField: "Accept-Language")
        request.httpBody = body
        do {
            let (data, response) = try await session.data(for: request)
            guard let http = response as? HTTPURLResponse else {
                throw HornetHTTPError.network(URLError(.badServerResponse))
            }
            return (data, http.statusCode)
        } catch let error as HornetHTTPError {
            throw error
        } catch {
            throw HornetHTTPError.network(error)
        }
    }

    private func decode<T: Decodable>(_ data: Data, _ status: Int) throws -> T {
        guard (200..<300).contains(status) else { throw error(data, status) }
        do { return try decoder.decode(T.self, from: data) }
        catch { throw HornetHTTPError.decoding(error) }
    }

    private func error(_ data: Data, _ status: Int) -> HornetHTTPError {
        let message = (try? decoder.decode(ErrorEnvelope.self, from: data))?.message ?? "Request failed"
        switch status {
        case 404: return .notFound(message)
        case 429: return .tooManyRequests(message)
        default:  return .server(message)
        }
    }

    /// The backend answers `{"detail": {"code", "message"}}` for its own errors and
    /// `{"detail": "Not Found"}` for the ones FastAPI raises itself. The first copy of this app read
    /// `error.message`, which the backend has never sent.
    struct ErrorEnvelope: Decodable {
        let message: String?

        private enum CodingKeys: String, CodingKey { case detail }
        private struct Detail: Decodable { let message: String? }

        init(from decoder: Decoder) throws {
            let container = try decoder.container(keyedBy: CodingKeys.self)
            if let detail = try? container.decode(Detail.self, forKey: .detail) {
                message = detail.message
            } else {
                message = try? container.decode(String.self, forKey: .detail)
            }
        }
    }
}
