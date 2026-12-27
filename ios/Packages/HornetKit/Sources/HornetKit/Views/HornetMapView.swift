import SwiftUI
import MapKit

struct HornetMapView: View {
    @EnvironmentObject var vm: HornetViewModel

    var body: some View {
        Group {
            if vm.isLoading && vm.nests == nil {
                ProgressView()
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else if let geoJSON = vm.nests {
                if HornetEnvironment.drawsStaticMap {
                    StaticMapContent(features: geoJSON.features)
                } else {
                    MapContent(features: geoJSON.features)
                }
            } else {
                ContentUnavailableView(
                    NSLocalizedString("hornets.map.noNests", comment: ""),
                    systemImage: "map",
                    description: Text(NSLocalizedString("hornets.map.hint", comment: ""))
                )
            }
        }
        .task { await vm.loadNests() }
    }
}

/// Where the hornet map points, worked out without a map (#555).
///
/// Its own type because `MapContent` is private and this arithmetic is the half of the screen a
/// test can reach: no simulator, no MapKit view, no location permission.
enum HornetMapRegion {
    /// Most of western Europe, and the view nobody should ever actually see: what is left when
    /// the device will not say where it is and nobody has reported a nest anywhere.
    ///
    /// It used to be the *only* view. The map opened at 47.0/2.0 with an eight-degree span —
    /// the middle of France — and never moved again, not even to the nests it was drawing, so a
    /// beekeeper in Saxony opened the hornet map and looked at Bourges.
    static let wideEurope = MKCoordinateRegion(
        center: CLLocationCoordinate2D(latitude: 50.0, longitude: 9.0),
        span: MKCoordinateSpan(latitudeDelta: 16, longitudeDelta: 16)
    )

    /// Close enough to tell one village from the next.
    static let nearbySpan = MKCoordinateSpan(latitudeDelta: 0.12, longitudeDelta: 0.12)

    /// The region that holds every reported nest, or nil when there are none.
    static func around(_ features: [HornetNestFeature]) -> MKCoordinateRegion? {
        let points = features.map {
            CLLocationCoordinate2D(latitude: $0.geometry.coordinates[1],
                                   longitude: $0.geometry.coordinates[0])
        }
        guard let first = points.first else { return nil }

        var minLat = first.latitude, maxLat = first.latitude
        var minLon = first.longitude, maxLon = first.longitude
        for point in points.dropFirst() {
            minLat = min(minLat, point.latitude);  maxLat = max(maxLat, point.latitude)
            minLon = min(minLon, point.longitude); maxLon = max(maxLon, point.longitude)
        }

        let center = CLLocationCoordinate2D(latitude: (minLat + maxLat) / 2,
                                            longitude: (minLon + maxLon) / 2)
        // A floor on the span, or a single nest fills the screen at a zoom where the map is one
        // green square; the 1.4 keeps the outermost pins off the edge.
        return MKCoordinateRegion(
            center: center,
            span: MKCoordinateSpan(
                latitudeDelta: max((maxLat - minLat) * 1.4, nearbySpan.latitudeDelta),
                longitudeDelta: max((maxLon - minLon) * 1.4, nearbySpan.longitudeDelta)
            )
        )
    }

    /// Where to point once the device has answered. `nil` means it did not.
    static func forBeekeeper(at location: CLLocationCoordinate2D) -> MKCoordinateRegion {
        MKCoordinateRegion(center: location, span: nearbySpan)
    }
}

/// Where a point lands on a drawn map, as fractions of its width and height (0...1, y downwards).
/// Its own function so a test can reach it without a view.
enum HornetStaticMap {
    static func unitPoint(latitude: Double, longitude: Double,
                          in region: MKCoordinateRegion) -> CGPoint {
        let x = (longitude - (region.center.longitude - region.span.longitudeDelta / 2))
            / region.span.longitudeDelta
        let y = ((region.center.latitude + region.span.latitudeDelta / 2) - latitude)
            / region.span.latitudeDelta
        return CGPoint(x: x, y: y)
    }
}

/// The map for the store pictures: fields, a river and two roads, with the nests where they are.
/// An illustration, and it says so by being one; it is never shown outside `-mockStoreData`.
private struct StaticMapContent: View {
    let features: [HornetNestFeature]

    var body: some View {
        GeometryReader { geo in
            let region = HornetMapRegion.around(features) ?? HornetMapRegion.wideEurope
            ZStack {
                Color(red: 0.90, green: 0.94, blue: 0.84)
                Canvas { context, size in
                    func p(_ x: Double, _ y: Double) -> CGPoint {
                        CGPoint(x: x * size.width, y: y * size.height)
                    }
                    var fields = Path()
                    fields.addRoundedRect(in: CGRect(x: 0.04 * size.width, y: 0.10 * size.height,
                                                     width: 0.40 * size.width, height: 0.22 * size.height),
                                          cornerSize: CGSize(width: 18, height: 18))
                    fields.addRoundedRect(in: CGRect(x: 0.52 * size.width, y: 0.46 * size.height,
                                                     width: 0.42 * size.width, height: 0.26 * size.height),
                                          cornerSize: CGSize(width: 18, height: 18))
                    context.fill(fields, with: .color(Color(red: 0.98, green: 0.93, blue: 0.78)))
                    var wood = Path()
                    wood.addEllipse(in: CGRect(x: 0.06 * size.width, y: 0.62 * size.height,
                                               width: 0.36 * size.width, height: 0.22 * size.height))
                    context.fill(wood, with: .color(Color(red: 0.74, green: 0.86, blue: 0.68)))
                    var river = Path()
                    river.move(to: p(0.62, 0))
                    river.addCurve(to: p(0.30, 1), control1: p(0.95, 0.30), control2: p(0.10, 0.62))
                    context.stroke(river, with: .color(Color(red: 0.62, green: 0.80, blue: 0.93)),
                                   style: StrokeStyle(lineWidth: 22, lineCap: .round))
                    var road = Path()
                    road.move(to: p(0, 0.40))
                    road.addCurve(to: p(1, 0.58), control1: p(0.35, 0.28), control2: p(0.65, 0.72))
                    road.move(to: p(0.20, 0))
                    road.addCurve(to: p(0.85, 1), control1: p(0.30, 0.45), control2: p(0.80, 0.55))
                    context.stroke(road, with: .color(.white),
                                   style: StrokeStyle(lineWidth: 9, lineCap: .round))
                }
                ForEach(features, id: \.properties.id) { feature in
                    let at = HornetStaticMap.unitPoint(
                        latitude: feature.geometry.coordinates[1],
                        longitude: feature.geometry.coordinates[0], in: region)
                    NestPin(status: feature.properties.status)
                        .position(x: at.x * geo.size.width, y: at.y * geo.size.height)
                }
            }
        }
        .overlay(alignment: .bottomLeading) {
            MapLegend().padding(12)
        }
    }
}

private struct MapContent: View {
    let features: [HornetNestFeature]

    @State private var position: MapCameraPosition = .region(HornetMapRegion.wideEurope)
    private let locator = OneTimeLocator()

    var body: some View {
        Map(position: $position) {
            ForEach(features, id: \.properties.id) { feature in
                let coord = CLLocationCoordinate2D(
                    latitude: feature.geometry.coordinates[1],
                    longitude: feature.geometry.coordinates[0]
                )
                Annotation(
                    feature.properties.notes ?? feature.properties.status,
                    coordinate: coord
                ) {
                    NestPin(status: feature.properties.status)
                }
            }
        }
        .overlay(alignment: .bottomLeading) {
            MapLegend()
                .padding(12)
        }
        .task {
            // The nests first, so the map is right the moment it is drawn, and the beekeeper
            // second, because the fix takes a moment and must not hold the screen.
            if let fitted = HornetMapRegion.around(features) {
                position = .region(fitted)
            }
            // Only if permission is already there: a prompt that appears because somebody
            // opened a map is a prompt they refuse, and the refusal would also cost the report
            // form, where the location is the point.
            if let here = await locator.locateIfAlreadyAllowed() {
                position = .region(HornetMapRegion.forBeekeeper(at: here.coordinate))
            }
        }
    }
}

private struct NestPin: View {
    let status: String

    var color: Color {
        switch status {
        case "destruction_ordered": return .yellow
        case "destroyed":           return .green
        default:                    return .red
        }
    }

    var body: some View {
        ZStack {
            Circle()
                .fill(color)
                .frame(width: 20, height: 20)
            Image(systemName: "ant.fill")
                .resizable()
                .scaledToFit()
                .frame(width: 10, height: 10)
                .foregroundColor(.white)
        }
    }
}

private struct MapLegend: View {
    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            LegendRow(color: .red,    label: NSLocalizedString("hornets.map.status.found", comment: ""))
            LegendRow(color: .yellow, label: NSLocalizedString("hornets.map.status.ordered", comment: ""))
            LegendRow(color: .green,  label: NSLocalizedString("hornets.map.status.destroyed", comment: ""))
        }
        .padding(10)
        .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 10))
    }
}

private struct LegendRow: View {
    let color: Color
    let label: String

    var body: some View {
        HStack(spacing: 6) {
            Circle().fill(color).frame(width: 12, height: 12)
            Text(label).font(.caption)
        }
    }
}
