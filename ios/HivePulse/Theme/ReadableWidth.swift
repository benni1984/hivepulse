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

extension View {
    /// On an iPad running iPadOS 18 or later the five tabs can also be opened as a sidebar (the
    /// button at the start of the tab row); the places and their order are the same. On an iPhone
    /// the style draws the ordinary bottom bar, so nothing changes there, and before iPadOS 18
    /// there is no sidebar to offer.
    @ViewBuilder
    func adaptiveSidebar() -> some View {
        if #available(iOS 18, *) {
            tabViewStyle(.sidebarAdaptable)
        } else {
            self
        }
    }
}
