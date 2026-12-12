import Foundation
@testable import HornetKit

func makeHornetPage<T: Codable>(_ items: [T], page: Int = 1, pages: Int = 1, perPage: Int = 50) -> HornetPage<T> {
    HornetPage(items: items, total: items.count, page: page, perPage: perPage, pages: pages)
}

// MARK: - Hornet helpers

func makeHornetStats() -> HornetStats {
    HornetStats(totalCaught: 42, totalNests: 7, destroyedNests: 2,
                pendingSightings: 3, confirmedSightings: 5, totalTraps: 4)
}

func makeHornetTrap(accessCode: String = "ABCD1234") -> HornetTrapOut {
    HornetTrapOut(id: "t-1", accessCode: accessCode, name: "Garden trap",
                  latitude: 48.85, longitude: 2.35, notes: "Near roses",
                  ownerName: "Bob", createdAt: Date(), totalCaught: 7,
                  catches: [
                    HornetTrapCatchOut(id: "c-1", trapId: "t-1", count: 4,
                                       caughtOn: "2026-05-10", createdAt: Date()),
                    HornetTrapCatchOut(id: "c-2", trapId: "t-1", count: 3,
                                       caughtOn: "2026-05-11", createdAt: Date()),
                  ])
}

func makeHornetNearby() -> HornetTrapNearbyOut {
    HornetTrapNearbyOut(accessCode: "ABCD1234", name: "Garden trap",
                        latitude: 48.85, longitude: 2.35, distanceM: 15, totalCaught: 7)
}

func makeHornetNestGeoJSON() -> HornetNestGeoJSON {
    HornetNestGeoJSON(type: "FeatureCollection", features: [
        HornetNestFeature(
            type: "Feature",
            geometry: HornetNestGeometry(type: "Point", coordinates: [2.35, 48.85]),
            properties: HornetNestProperties(
                id: "n-1", status: "found",
                reporterName: nil, notes: nil, photoUrl: nil,
                createdAt: "2026-05-01T10:00:00"
            )
        )
    ])
}

func makeHornetSighting(id: String = "s-1") -> HornetSightingOut {
    HornetSightingOut(id: id, photoUrl: "https://example.com/s.jpg",
                      description: "Near flowers", reporterName: "Alice",
                      status: "pending", yesVotes: 2, noVotes: 1,
                      createdAt: Date(), latitude: 48.85, longitude: 2.35)
}

// MARK: - MockHornetService

final class MockHornetService: HornetServiceProtocol {
    var statsResult: Result<HornetStats, Error> = .success(makeHornetStats())
    var nestsResult: Result<HornetNestGeoJSON, Error> = .success(makeHornetNestGeoJSON())
    var sightingsResult: Result<HornetPage<HornetSightingOut>, Error> = .success(makeHornetPage([makeHornetSighting()]))
    var submitCatchResult: Result<HornetCatchOut, Error> = .success(
        HornetCatchOut(id: "c-1", count: 3, latitude: nil, longitude: nil, createdAt: Date()))
    var submitNestResult: Result<HornetNestOut, Error> = .success(
        HornetNestOut(id: "n-new", latitude: 48.85, longitude: 2.35, status: "found",
                      reporterName: nil, notes: nil, photoUrl: nil,
                      createdAt: Date(), updatedAt: Date()))
    var submitSightingResult: Result<HornetSightingOut, Error> = .success(makeHornetSighting())
    var voteError: Error? = nil
    var reportError: Error? = nil
    private(set) var reported: [String] = []
    // Traps
    var createTrapResult: Result<HornetTrapOut, Error> = .success(makeHornetTrap())
    var getTrapResult: Result<HornetTrapOut, Error> = .success(makeHornetTrap())
    var addCatchResult: Result<HornetTrapCatchOut, Error> = .success(
        HornetTrapCatchOut(id: "c-new", trapId: "t-1", count: 2, caughtOn: "2026-05-15", createdAt: Date()))
    var nearbyResult: Result<[HornetTrapNearbyOut], Error> = .success([makeHornetNearby()])
    var geoJSONResult: Result<HornetTrapsGeoJSON, Error> = .success(
        HornetTrapsGeoJSON(type: "FeatureCollection", features: []))

    func getStats() async throws -> HornetStats { try statsResult.get() }
    func submitCatch(_ body: HornetCatchCreate) async throws -> HornetCatchOut { try submitCatchResult.get() }
    func getNests() async throws -> HornetNestGeoJSON { try nestsResult.get() }
    func submitNest(_ body: HornetNestCreate) async throws -> HornetNestOut { try submitNestResult.get() }
    func getSightings(page: Int) async throws -> HornetPage<HornetSightingOut> { try sightingsResult.get() }
    func submitSighting(_ body: HornetSightingCreate) async throws -> HornetSightingOut { try submitSightingResult.get() }
    func vote(sightingId: String, vote: String) async throws { if let e = voteError { throw e } }
    func report(sightingId: String) async throws {
        if let e = reportError { throw e }
        reported.append(sightingId)
    }
    func createTrap(_ body: HornetTrapCreate) async throws -> HornetTrapOut { try createTrapResult.get() }
    func getTrap(accessCode: String) async throws -> HornetTrapOut { try getTrapResult.get() }
    func addTrapCatch(accessCode: String, body: HornetTrapCatchCreate) async throws -> HornetTrapCatchOut { try addCatchResult.get() }
    func getNearbyTraps(lat: Double, lon: Double, radiusM: Int) async throws -> [HornetTrapNearbyOut] { try nearbyResult.get() }
    func getTrapsGeoJSON() async throws -> HornetTrapsGeoJSON { try geoJSONResult.get() }
}
