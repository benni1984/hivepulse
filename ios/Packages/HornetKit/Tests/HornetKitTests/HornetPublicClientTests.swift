import XCTest
@testable import HornetKit

/// The client the Asian Hornet Tracker app talks through. Its first copy was never run against the
/// server: it built the URL so that a query string became part of the path, and read an error shape
/// the backend has never sent. These tests fix both.
final class HornetPublicClientTests: XCTestCase {

    private struct Echo: Decodable { let path: String }

    final class StubProtocol: URLProtocol {
        static var handler: ((URLRequest) -> (Int, Data))?
        override class func canInit(with request: URLRequest) -> Bool { true }
        override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
        override func startLoading() {
            let (status, data) = Self.handler?(request) ?? (500, Data())
            let response = HTTPURLResponse(url: request.url!, statusCode: status, httpVersion: nil,
                                           headerFields: nil)!
            client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
            client?.urlProtocol(self, didLoad: data)
            client?.urlProtocolDidFinishLoading(self)
        }
        override func stopLoading() {}
    }

    private func client() -> HornetPublicClient {
        let config = URLSessionConfiguration.ephemeral
        config.protocolClasses = [StubProtocol.self]
        return HornetPublicClient(baseURL: URL(string: "https://example.test/api/v1")!,
                                  session: URLSession(configuration: config))
    }

    override func tearDown() {
        StubProtocol.handler = nil
        super.tearDown()
    }

    func test_queryStringStaysAQueryString() async throws {
        var seen: URL?
        StubProtocol.handler = { request in
            seen = request.url
            return (200, Data(#"{"path":"ok"}"#.utf8))
        }
        let _: Echo = try await client().get("hornets/sightings?page=2&per_page=12")
        XCTAssertEqual(seen?.absoluteString,
                       "https://example.test/api/v1/hornets/sightings?page=2&per_page=12")
    }

    func test_backendErrorShape_isReadAndMapped() async {
        StubProtocol.handler = { _ in
            (429, Data(#"{"detail":{"code":"RATE_LIMITED","message":"Slow down."}}"#.utf8))
        }
        do {
            try await client().postVoid("hornets/sightings/s-1/report", body: [String: String]())
            XCTFail("a 429 has to throw")
        } catch HornetHTTPError.tooManyRequests(let message) {
            XCTAssertEqual(message, "Slow down.")
        } catch {
            XCTFail("wrong error: \(error)")
        }
    }

    func test_fastApiPlainDetail_isReadAndMapped() async {
        StubProtocol.handler = { _ in (404, Data(#"{"detail":"Not Found"}"#.utf8)) }
        do {
            let _: Echo = try await client().get("hornets/nope")
            XCTFail("a 404 has to throw")
        } catch HornetHTTPError.notFound(let message) {
            XCTAssertEqual(message, "Not Found")
        } catch {
            XCTFail("wrong error: \(error)")
        }
    }

    func test_backendDates_naiveUtcWithMicroseconds_parse() throws {
        let date = HornetBackendDate.parse("2026-09-13T13:18:13.734534")
        let expected = DateComponents(calendar: Calendar(identifier: .gregorian),
                                      timeZone: TimeZone(identifier: "UTC"),
                                      year: 2026, month: 9, day: 13, hour: 13, minute: 18, second: 13)
        XCTAssertEqual(try XCTUnwrap(date).timeIntervalSince1970,
                       try XCTUnwrap(expected.date).timeIntervalSince1970, accuracy: 1)
    }

    func test_today_isWrittenAsAGregorianDay() {
        let day = HornetDay.today()
        XCTAssertNotNil(day.range(of: #"^\d{4}-\d{2}-\d{2}$"#, options: .regularExpression), day)
    }
}
