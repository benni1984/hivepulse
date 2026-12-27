import Foundation

protocol HornetServiceProtocol {
    func getStats() async throws -> HornetStats
    func submitCatch(_ body: HornetCatchCreate) async throws -> HornetCatchOut
    func getNests() async throws -> HornetNestGeoJSON
    func submitNest(_ body: HornetNestCreate) async throws -> HornetNestOut
    func getSightings(page: Int) async throws -> HornetPage<HornetSightingOut>
    func submitSighting(_ body: HornetSightingCreate) async throws -> HornetSightingOut
    func vote(sightingId: String, vote: String) async throws
    func report(sightingId: String) async throws
    // Traps
    func createTrap(_ body: HornetTrapCreate) async throws -> HornetTrapOut
    func getTrap(accessCode: String) async throws -> HornetTrapOut
    func addTrapCatch(accessCode: String, body: HornetTrapCatchCreate) async throws -> HornetTrapCatchOut
    func getNearbyTraps(lat: Double, lon: Double, radiusM: Int) async throws -> [HornetTrapNearbyOut]
    func getTrapsGeoJSON() async throws -> HornetTrapsGeoJSON
}

struct HornetService: HornetServiceProtocol {
    private var client: HornetHTTPClient { HornetEnvironment.client }

    func getStats() async throws -> HornetStats {
        try await client.get("hornets/stats")
    }

    func submitCatch(_ body: HornetCatchCreate) async throws -> HornetCatchOut {
        try await client.post("hornets/catches", body: body)
    }

    func getNests() async throws -> HornetNestGeoJSON {
        try await client.get("hornets/nests")
    }

    func submitNest(_ body: HornetNestCreate) async throws -> HornetNestOut {
        try await client.post("hornets/nests", body: body)
    }

    func getSightings(page: Int = 1) async throws -> HornetPage<HornetSightingOut> {
        try await client.get("hornets/sightings?page=\(page)&per_page=12")
    }

    func submitSighting(_ body: HornetSightingCreate) async throws -> HornetSightingOut {
        try await client.post("hornets/sightings", body: body)
    }

    func vote(sightingId: String, vote: String) async throws {
        try await client.postVoid(
            "hornets/sightings/\(sightingId)/vote",
            body: HornetVote(vote: vote)
        )
    }

    func report(sightingId: String) async throws {
        try await client.postVoid("hornets/sightings/\(sightingId)/report", body: EmptyReportBody())
    }

    // MARK: - Traps

    func createTrap(_ body: HornetTrapCreate) async throws -> HornetTrapOut {
        try await client.post("hornets/traps", body: body)
    }

    func getTrap(accessCode: String) async throws -> HornetTrapOut {
        try await client.get("hornets/traps/\(accessCode.uppercased())")
    }

    func addTrapCatch(accessCode: String, body: HornetTrapCatchCreate) async throws -> HornetTrapCatchOut {
        try await client.post("hornets/traps/\(accessCode.uppercased())/catches", body: body)
    }

    func getNearbyTraps(lat: Double, lon: Double, radiusM: Int = 50) async throws -> [HornetTrapNearbyOut] {
        try await client.get("hornets/traps/nearby?lat=\(lat)&lon=\(lon)&radius_m=\(radiusM)")
    }

    func getTrapsGeoJSON() async throws -> HornetTrapsGeoJSON {
        try await client.get("hornets/traps/geojson")
    }
}

/// The report call has no body; the client wants something to encode.
private struct EmptyReportBody: Encodable {}
