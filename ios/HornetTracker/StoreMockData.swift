import Foundation
import HornetKit
import UIKit

/// Fixed answers for the store screenshots (`-mockStoreData`).
///
/// A store picture must not depend on what the community happened to report this week, nor show a
/// stranger's name or position. With the launch argument the tracker talks to this protocol instead
/// of the server; without it nothing here is ever reached. HivePulse does the same with its own
/// `MockURLProtocol`, and for the same reason.
final class StoreMockProtocol: URLProtocol {

    /// A session whose every request is answered from `answer(path:)`.
    static func session() -> URLSession {
        let config = URLSessionConfiguration.ephemeral
        config.protocolClasses = [StoreMockProtocol.self]
        return URLSession(configuration: config)
    }

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func stopLoading() {}

    override func startLoading() {
        let path = request.url?.path ?? ""
        if path.hasPrefix("/photos/") {
            let data = Self.illustration(seed: path)
            let response = HTTPURLResponse(url: request.url!, statusCode: 200,
                                           httpVersion: "HTTP/1.1",
                                           headerFields: ["Content-Type": "image/png"])!
            client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
            client?.urlProtocol(self, didLoad: data)
            client?.urlProtocolDidFinishLoading(self)
            return
        }
        let (status, body) = Self.answer(path: path, method: request.httpMethod ?? "GET")
        let response = HTTPURLResponse(url: request.url!, statusCode: status,
                                       httpVersion: "HTTP/1.1",
                                       headerFields: ["Content-Type": "application/json"])!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: Data(body.utf8))
        client?.urlProtocolDidFinishLoading(self)
    }

    /// A drawn stand-in for a community photo: the repository holds no photograph of a hornet that
    /// anybody may reuse, and a grey box with a spinner reads as a bug in a store picture.
    static func illustration(seed: String) -> Data {
        let hue = CGFloat(seed.utf8.reduce(0) { $0 + Int($1) } % 3) * 0.04 + 0.22
        let size = CGSize(width: 800, height: 520)
        let image = UIGraphicsImageRenderer(size: size).image { context in
            let colors = [UIColor(hue: hue, saturation: 0.45, brightness: 0.62, alpha: 1).cgColor,
                          UIColor(hue: hue + 0.05, saturation: 0.30, brightness: 0.85, alpha: 1).cgColor]
            let gradient = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(),
                                      colors: colors as CFArray, locations: [0, 1])!
            context.cgContext.drawLinearGradient(gradient, start: .zero,
                                                 end: CGPoint(x: size.width, y: size.height),
                                                 options: [])
            let config = UIImage.SymbolConfiguration(pointSize: 260, weight: .regular)
            if let glyph = UIImage(systemName: "ant.fill", withConfiguration: config)?
                .withTintColor(UIColor(red: 0.20, green: 0.14, blue: 0.05, alpha: 0.85),
                               renderingMode: .alwaysOriginal) {
                glyph.draw(at: CGPoint(x: (size.width - glyph.size.width) / 2,
                                       y: (size.height - glyph.size.height) / 2))
            }
        }
        return image.pngData() ?? Data()
    }

    // MARK: Answers

    /// Near Freiburg, where the Asian hornet has been spreading for years; nobody lives at these
    /// points in particular.
    static func answer(path: String, method: String) -> (Int, String) {
        if method != "GET" { return (200, "{}") }
        if path.hasSuffix("/hornets/stats") { return (200, stats) }
        if path.hasSuffix("/hornets/nests") { return (200, nests) }
        if path.hasSuffix("/hornets/sightings") { return (200, sightings) }
        if path.hasSuffix("/hornets/traps/geojson") { return (200, trapsGeoJSON) }
        if path.contains("/hornets/traps/nearby") { return (200, nearby) }
        return (404, "{\"detail\":{\"code\":\"NOT_FOUND\",\"message\":\"Not found.\"}}")
    }

    static let stats = """
    {"total_caught": 312, "total_nests": 9, "destroyed_nests": 6, "pending_sightings": 2,
     "confirmed_sightings": 14, "total_traps": 11}
    """

    private static func nest(_ id: String, _ lon: Double, _ lat: Double, _ status: String) -> String {
        """
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [\(lon), \(lat)]},
         "properties": {"id": "\(id)", "status": "\(status)", "reporter_name": null, "notes": null,
                        "photo_url": null, "created_at": "2026-09-14T08:30:00"}}
        """
    }

    static var nests: String {
        let features = [
            nest("n1", 7.842, 47.996, "destroyed"),
            nest("n2", 7.871, 48.012, "destroyed"),
            nest("n3", 7.815, 48.021, "destruction_ordered"),
            nest("n4", 7.889, 47.981, "reported"),
            nest("n5", 7.853, 48.034, "reported"),
        ].joined(separator: ",")
        return "{\"type\": \"FeatureCollection\", \"features\": [\(features)]}"
    }

    private static func sighting(_ id: String, _ status: String, _ yes: Int, _ no: Int,
                                 _ text: String) -> String {
        """
        {"id": "\(id)", "photo_url": "https://store-mock.invalid/photos/\(id).png", "description": "\(text)", "reporter_name": null,
         "status": "\(status)", "yes_votes": \(yes), "no_votes": \(no),
         "created_at": "2026-12-01T09:30:00", "latitude": null, "longitude": null}
        """
    }

    static var sightings: String {
        let items = [
            sighting("s1", "confirmed", 9, 0, "On the ivy by the garden wall"),
            sighting("s2", "pending", 2, 1, "At the bird feeder, late morning"),
            sighting("s3", "confirmed", 7, 1, "Hovering at the hive entrance"),
        ].joined(separator: ",")
        return "{\"items\": [\(items)], \"total\": 3, \"page\": 1, \"per_page\": 12, \"pages\": 1}"
    }

    static let trapsGeoJSON = """
    {"type": "FeatureCollection", "features": [
      {"type": "Feature", "geometry": {"type": "Point", "coordinates": [7.850, 48.000]},
       "properties": {"access_code": "AB12CD34", "name": "Orchard", "total_caught": 41}},
      {"type": "Feature", "geometry": {"type": "Point", "coordinates": [7.866, 48.018]},
       "properties": {"access_code": "EF56GH78", "name": "Apiary west", "total_caught": 23}}
    ]}
    """

    static let nearby = """
    [{"access_code": "AB12CD34", "name": "Orchard", "latitude": 48.000, "longitude": 7.850,
      "distance_m": 180, "total_caught": 41}]
    """
}

/// Points the shared tracker at `StoreMockProtocol` when the UI test asks for it.
enum StoreMock {
    static func installIfRequested(_ arguments: [String] = CommandLine.arguments) {
        guard arguments.contains("-mockStoreData") else { return }
        HornetEnvironment.client = HornetPublicClient(session: StoreMockProtocol.session())
        // `AsyncImage` loads through the shared session, so the pictures are answered by a
        // registered protocol rather than by the injected session above.
        URLProtocol.registerClass(StoreMockProtocol.self)
        HornetEnvironment.drawsStaticMap = true
    }
}
