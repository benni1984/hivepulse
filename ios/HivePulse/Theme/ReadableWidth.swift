import SwiftUI

/// How wide a screen's content may grow on an iPad (and on an Android tablet, which uses the same number).
///
/// The iPad runs the iPhone layout (#581): same tabs, same order, same screens. A bigger window does
/// not get a different navigation, it only stops forms, lists and cards from stretching across 1300
/// points. Nothing branches on the idiom or a size class: a phone is narrower than the cap, so the
/// frame changes nothing there. The camera and the maps are not capped.
enum ReadableWidth {
    static let points: CGFloat = 640
}

extension View {
    /// Centres the content at [ReadableWidth.points] at most; the sides keep the page background.
    func readableWidth() -> some View {
        frame(maxWidth: ReadableWidth.points)
            .frame(maxWidth: .infinity)
            .background(Color(.systemGroupedBackground).ignoresSafeArea())
    }
}
