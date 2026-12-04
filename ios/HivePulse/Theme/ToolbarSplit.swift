import SwiftUI
import UIKit

/// Where a screen's toolbar icons go (#581).
///
/// iPadOS 18 draws the tab bar as a row floating in the middle of the navigation bar's line. The
/// toolbar keeps only what is left beside that centred group — about 250 points on a 13" iPad —
/// and folds everything past it behind a "More" button. Three icons fit; the apiary page has five.
///
/// The fold is not only a different look. The menu iPadOS builds for it **is not in the app's
/// element tree**: a UI test taps "More" and then finds nothing at all, neither by identifier nor
/// by label, with no menu in the hierarchy a snapshot ten seconds later shows. Four of the eight
/// store screenshots are taken through buttons that end up there, so on an iPad that listing would
/// have been half a listing.
///
/// The space to the *left* of the centred group is just as empty — only the back button is there —
/// so on an iPad the icons are split across both sides, in the same order, and nothing folds. On
/// an iPhone, and on an iPad in a narrow split view where the tab bar sits at the bottom the way
/// it always did, everything stays where it was.
enum ToolbarSplit {

    /// Whether this screen should put its leading icons on the leading side.
    ///
    /// Both halves matter: the idiom, because an iPhone in landscape also reports a regular width
    /// and has no floating tab bar; the size class, because an iPad app in a narrow split view
    /// gets the old bottom bar back and with it the whole navigation bar.
    static func splits(idiom: UIUserInterfaceIdiom,
                       horizontalSizeClass: UserInterfaceSizeClass?) -> Bool {
        idiom == .pad && horizontalSizeClass == .regular
    }
}
