import SwiftUI
import UIKit

/// The tour engine: it points at the real control and waits for the real tap (#449).
///
/// On the website this is a DOM overlay. Here there is no DOM, so the targets report their own
/// position — `.tourAnchor(id)` measures the view in window coordinates and hands the rectangle
/// to the controller — and the overlay draws over the rectangle it is handed. That is the whole
/// difference between the two engines, and the reason they could not be shared. Android does the
/// same thing with `onGloballyPositioned`; the three files read alike on purpose.
///
/// **Why a store and not a `PreferenceKey`.** The first version published the rectangles through
/// a preference and drew over the tab view. A preference only travels *up* the view it was set
/// in, so a control inside a sheet (the apiary form) or in a navigation bar never reached the
/// overlay: the second step of the first tour said "this control is not on this screen" over a
/// screen that had it. A measurement written into a store reaches whoever asks, wherever the view
/// lives.
///
/// **Which is why a sheet needs an overlay of its own.** A sheet is drawn above everything under
/// it, the overlay included. A view that hosts anchors says `.tourOverlay(inSheet: true)`; that
/// overlay draws only for anchors measured inside it, and only the root one ever shows the "I
/// cannot find it" card.
///
/// **One shade with the target cut out of it**, where the website draws four rectangles around
/// the target instead. The website needs the four because a `<div>` over a button swallows the
/// click. Here the shade is drawn with `.allowsHitTesting(false)`, so every touch goes straight
/// through to the control below — lit one included. Nothing intercepts and replays its tap, which
/// is the kind of cleverness that breaks on the one control nobody tested.
///
/// **Three things the engine owes the beekeeper**, learned from how these go wrong:
///
///  1. **Never trap them.** A step waiting for a tap that cannot happen — a disabled button, a
///     control two screens away — would otherwise sit there for ever. If the anchor has not
///     reported itself within `findTimeout` the overlay says so and offers to skip or leave.
///  2. **Always escapable.** Every step shows a way out.
///  3. **Announce itself.** The caption is an accessibility element VoiceOver is moved to on
///     every step.

// MARK: - The anchors

private struct TourInSheetKey: EnvironmentKey {
    static let defaultValue = false
}

extension EnvironmentValues {
    /// Set by `.tourOverlay(inSheet: true)`: the anchors below it belong to a sheet's overlay.
    var tourInSheet: Bool {
        get { self[TourInSheetKey.self] }
        set { self[TourInSheetKey.self] = newValue }
    }
}

extension View {
    /// Marks a view as something a tour can point at.
    ///
    /// The tap is observed with a simultaneous gesture and never consumed, which is this
    /// platform's equivalent of the website's capture-phase listener: the engine learns that the
    /// control was pressed without standing between the finger and the button.
    ///
    /// **Except on a `NavigationLink`**, where a `TapGesture` — simultaneous or not — competes
    /// with the link's own and the navigation stops happening. That is not a tour bug a test
    /// would report as one: every test that opens an apiary fails instead, which is how this was
    /// found. A link like that is a `.navigates` step and passes `observesTap: false`; the engine
    /// then takes the *next* step's control showing up as the tap, which is the only way it can
    /// go. That covers the links in the navigation bar too.
    func tourAnchor(_ id: String, observesTap: Bool = true) -> some View {
        self
            .background(TourFrameReader(id: id))
            .modifier(TourTapObserver(id: id, enabled: observesTap))
    }

    /// Draws the tour over this view. The app root has one (`TourHost`); a sheet that hosts
    /// anchors needs its own, because it is drawn above the root's.
    @MainActor
    func tourOverlay(inSheet: Bool = false) -> some View {
        self
            .modifier(TourOverlay(controller: TourController.shared, inSheet: inSheet))
            .environment(\.tourInSheet, inSheet)
    }

    /// Lets the tour take the beekeeper to this screen of the apiaries tab, or away from it
    /// (`depth`: 0 the list, 1 an apiary, 2 a hive). `open` opens the screen below this one, and
    /// `canOpen` says there is something to open (its data has arrived). `busy` is true while a sheet
    /// of this screen is up: leaving then would pull the screen out from under it.
    @MainActor
    func tourDepth(_ depth: Int, open: Binding<Bool>? = nil, canOpen: Bool = false,
                   busy: Bool = false) -> some View {
        self.modifier(TourDepth(controller: TourController.shared, depth: depth, open: open,
                                canOpen: canOpen, busy: busy))
    }
}

/// See `View.tourDepth`. Only the screen the beekeeper is looking at moves: a pushed one pops
/// itself when the step lives higher up, the list or an apiary pushes the first of what it holds
/// when the step lives lower down.
private struct TourDepth: ViewModifier {
    @ObservedObject var controller: TourController
    let depth: Int
    let open: Binding<Bool>?
    let canOpen: Bool
    let busy: Bool
    @Environment(\.dismiss) private var dismiss

    func body(content: Content) -> some View {
        content
            .onAppear {
                controller.screenAppeared(depth: depth)
                move()
            }
            .onChange(of: controller.wantedDepth) { _, _ in move() }
            .onChange(of: canOpen) { _, _ in move() }
            .onChange(of: busy) { _, _ in move() }
    }

    private func move() {
        guard let want = controller.wantedDepth,
              controller.screenDepth == depth, !busy else { return }
        if want < depth {
            dismiss()
        } else if want > depth, canOpen, let open, !open.wrappedValue {
            open.wrappedValue = true
        }
    }
}

/// Measures the view it is the background of, in window coordinates, and keeps the controller
/// told. It also takes the measurement back when the view goes, so a screen that has been left
/// does not stay lit.
private struct TourFrameReader: View {
    let id: String
    @Environment(\.tourInSheet) private var inSheet

    var body: some View {
        GeometryReader { proxy in
            let frame = proxy.frame(in: .global)
            Color.clear
                .onAppear { TourController.shared.report(id, frame: frame, inSheet: inSheet) }
                .onChange(of: frame) { _, new in
                    TourController.shared.report(id, frame: new, inSheet: inSheet)
                }
                .onDisappear { TourController.shared.report(id, frame: nil, inSheet: inSheet) }
        }
    }
}

private struct TourTapObserver: ViewModifier {
    let id: String
    let enabled: Bool

    func body(content: Content) -> some View {
        if enabled {
            content.simultaneousGesture(TapGesture().onEnded { TourController.shared.tapped(id) })
        } else {
            content
        }
    }
}

/// The tab bar is UIKit's, and a `tabItem` label is not a live view that could measure itself.
/// So the slot of a tab is read off the bar itself.
///
/// **It used to be the bar's width split evenly by five, and that is an iPhone assumption.** There
/// the five buttons do fill the bar, so the arithmetic lands on them. On an iPad they are a group
/// in the *middle* of a row as wide as the screen, so every fifth of that width points at empty
/// chrome — the first tour step would light up the left edge and the beekeeper would look at
/// nothing. The buttons are therefore measured where UIKit will give them to us, and the even
/// split stays only as the answer of last resort (#449).
///
/// **And on an iPad there is no `UITabBar` to read at all** (#581). From iPadOS 18 the system
/// draws a `TabView`'s tabs as a row of its own, floating at the top of the window; XCUITest
/// reports no `TabBar` element for it and this search found no bar either, which left a tab step
/// saying "not on this screen". The row has no public class to ask for, so it is found by its
/// shape — `count` controls of one height, side by side, filling the width of an edge of the
/// window — and that shape is checked in `looksLikeATabRow` so it can be tested without a window.
@MainActor
enum TabBarLocator {
    static func frame(ofTab index: Int, of count: Int = 5) -> CGRect? {
        guard let window = UIApplication.shared.connectedScenes
                .compactMap({ $0 as? UIWindowScene })
                .flatMap({ $0.windows })
                .first(where: { $0.isKeyWindow }) else { return nil }

        if let bar = tabBar(in: window), !bar.isHidden, bar.bounds.width > 0 {
            return slot(ofTab: index, of: count,
                        bar: bar.convert(bar.bounds, to: nil),
                        buttons: buttonFrames(of: bar))
        }
        if let row = tabRow(in: window, count: count) {
            return slot(ofTab: index, of: count, bar: row.row, buttons: row.buttons)
        }
        return nil
    }

    /// Does this look like the bar of tabs? All rectangles are in window coordinates.
    ///
    /// The point of asking is that the search below walks the whole window, so it has to tell a
    /// row of tabs from a toolbar, a segmented control or five cells of a list. What a tab bar is,
    /// on both idioms: as wide as an edge of the window, sitting at that edge, holding exactly the
    /// tabs, all of one height and side by side.
    static func looksLikeATabRow(row: CGRect, buttons: [CGRect], window: CGRect, count: Int) -> Bool {
        guard count > 0, buttons.count == count else { return false }
        guard row.width >= window.width / 2, row.height > 0 else { return false }
        // At the top (iPad) or at the bottom (iPhone), never in the middle of the content.
        guard row.minY < window.minY + window.height / 5
                || row.maxY > window.maxY - window.height / 5 else { return false }

        guard let first = buttons.first else { return false }
        for button in buttons {
            guard button.width > 0, button.height > 0 else { return false }
            // One height, one baseline: a row, not a column and not a grid.
            guard abs(button.minY - first.minY) < 1, abs(button.height - first.height) < 1 else { return false }
            guard row.insetBy(dx: -1, dy: -1).contains(button) else { return false }
        }
        // Left to right, and not on top of one another. Widths differ: on an iPad each button is
        // as wide as its own label.
        for (earlier, later) in zip(buttons, buttons.dropFirst()) {
            guard earlier.maxX <= later.minX + 1 else { return false }
        }
        return true
    }

    /// The geometry on its own, so it can be tested without a window on screen.
    /// `buttons` are in the same coordinate space as `bar`; an empty or unexpected list falls back
    /// to the even split.
    static func slot(ofTab index: Int, of count: Int, bar: CGRect, buttons: [CGRect]) -> CGRect? {
        guard count > 0, index >= 0, index < count else { return nil }
        guard bar.width > 0, bar.height > 0 else { return nil }
        if buttons.count == count {
            let rect = buttons[index]
            // The bar's own height, not the button's: the shade should cut around the whole slot
            // the finger aims at, which on both devices is taller than the icon and its label.
            if rect.width > 0 {
                return CGRect(x: rect.minX, y: bar.minY, width: rect.width, height: bar.height)
            }
        }
        let width = bar.width / CGFloat(count)
        return CGRect(x: bar.minX + width * CGFloat(index), y: bar.minY,
                      width: width, height: bar.height)
    }

    /// UIKit's tab buttons are `UIControl`s and private otherwise. Ordered left to right, because
    /// that is the order `MainTabView` declares them in and the order the beekeeper sees.
    private static func buttonFrames(of bar: UITabBar) -> [CGRect] {
        bar.subviews
            .filter { $0 is UIControl && !$0.isHidden && $0.bounds.width > 0 && $0.bounds.height > 0 }
            .map { $0.convert($0.bounds, to: nil) }
            .sorted { $0.minX < $1.minX }
    }

    private static func tabBar(in view: UIView) -> UITabBar? {
        if let bar = view as? UITabBar { return bar }
        for child in view.subviews {
            if let bar = tabBar(in: child) { return bar }
        }
        return nil
    }

    /// The iPad's row of tabs, which is no `UITabBar`. The shallowest view whose own controls look
    /// like the tabs wins; navigation bars and toolbars are skipped whole, because a toolbar of
    /// five icons at the top of the window is the one thing that would otherwise pass the shape
    /// test.
    private static func tabRow(in window: UIWindow, count: Int) -> (row: CGRect, buttons: [CGRect])? {
        let bounds = window.convert(window.bounds, to: nil)

        func search(_ view: UIView) -> (row: CGRect, buttons: [CGRect])? {
            if view is UINavigationBar || view is UIToolbar { return nil }
            guard !view.isHidden, view.alpha > 0.01 else { return nil }

            let buttons = view.subviews
                .filter { $0 is UIControl && !$0.isHidden && $0.alpha > 0.01 }
                .map { $0.convert($0.bounds, to: nil) }
                .sorted { $0.minX < $1.minX }
            let row = view.convert(view.bounds, to: nil)
            if looksLikeATabRow(row: row, buttons: buttons, window: bounds, count: count) {
                return (row, buttons)
            }
            for child in view.subviews {
                if let found = search(child) { return found }
            }
            return nil
        }

        return search(window)
    }
}

private extension CGRect {
    func isClose(to other: CGRect) -> Bool {
        abs(minX - other.minX) < 0.5 && abs(minY - other.minY) < 0.5
            && abs(width - other.width) < 0.5 && abs(height - other.height) < 0.5
    }
}

// MARK: - The controller

@MainActor
final class TourController: ObservableObject {
    static let shared = TourController()

    /// The anchors that are a slot of the tab bar rather than a view.
    static let tabAnchors: [String: RootTab] = [
        TourAnchors.scanTab: .scan,
        TourAnchors.hornetsTab: .hornets,
    ]

    @Published private(set) var activeId: String?
    @Published private(set) var index = 0
    /// How deep in the apiaries tab the beekeeper is (0 list, 1 apiary, 2 hive): each of those
    /// screens says so when it appears. See `TourAnchors.depth(of:)`.
    private(set) var screenDepth = 0
    /// Where the current step needs the beekeeper to be, while they are not there yet.
    @Published private(set) var wantedDepth: Int?
    /// Set by the host so a step can send the beekeeper to the tab it lives on.
    var selectTab: ((RootTab) -> Void)?

    private struct Reported {
        var rect: CGRect
        var inSheet: Bool
    }

    /// Where every anchor on screen is, in window coordinates. Not `@Published`: views report on
    /// every layout pass, and only the step that is showing cares (see `report`).
    private var reported: [String: Reported] = [:]

    private let onboarding: OnboardingStore

    init(onboarding: OnboardingStore = OnboardingStore()) {
        self.onboarding = onboarding
    }

    var tour: Tour? { activeId.flatMap(Tours.byId) }
    var step: TourStep? {
        guard let tour, index < tour.steps.count else { return nil }
        return tour.steps[index]
    }

    func start(_ id: String) {
        guard let tour = Tours.byId(id) else { return }
        index = 0
        activeId = id
        // Take them to where the first step lives, before anything is drawn. Without this, every
        // tour started from Settings would open on "the control for this step is not on this
        // screen" — honest, and useless.
        settle(navigate: true)
    }

    func stop() {
        activeId = nil
        wantedDepth = nil
    }

    /// `navigate` is false when the step is moving on because the screen it was waiting for has
    /// just arrived: the beekeeper is where they need to be, and sending them anywhere would only
    /// get in the way.
    func next(navigate: Bool = true) {
        guard let tour else { return }
        guard index + 1 < tour.steps.count else {
            onboarding.markTourFinished(tour.id)
            activeId = nil
            wantedDepth = nil
            return
        }
        index += 1
        settle(navigate: navigate)
    }

    /// Gets the beekeeper to the tab and the screen the current step is on.
    private func settle(navigate: Bool) {
        guard let step else { wantedDepth = nil; return }
        let depth = TourAnchors.depth(of: step.anchor)
        if let tab = step.tab {
            selectTab?(tab)
        } else if depth != nil {
            selectTab?(.apiaries)
        }
        guard navigate, let depth, depth != screenDepth else { wantedDepth = nil; return }
        wantedDepth = depth
    }

    /// Called by the screens of the apiaries tab as they come into view.
    func screenAppeared(depth: Int) {
        screenDepth = depth
        if wantedDepth == depth { wantedDepth = nil }
    }

    /// Called by `tourAnchor` when a control the current step points at is pressed.
    func tapped(_ anchor: String) {
        guard let step, step.anchor == anchor, step.advance == .tap else { return }
        next()
    }

    /// Called when the beekeeper has chosen a tab: ends a `.tabSelected` step that points at it.
    func tabSelected(_ tab: RootTab) {
        guard let step, step.advance == .tabSelected,
              Self.tabAnchors[step.anchor] == tab else { return }
        next()
    }

    /// Where `anchor` is, as measured by the screen it is in. `inSheet` picks which overlay is
    /// asking: the root's sees what is under the sheets, a sheet's sees what is in it.
    func frame(for anchor: String, inSheet: Bool) -> CGRect? {
        if let tab = Self.tabAnchors[anchor] {
            return inSheet ? nil : TabBarLocator.frame(ofTab: tab.rawValue)
        }
        guard let found = reported[anchor], found.inSheet == inSheet else { return nil }
        return found.rect
    }

    /// Called by the anchored view when it appears, moves, or goes. `frame == nil` takes the
    /// measurement back.
    func report(_ id: String, frame: CGRect?, inSheet: Bool) {
        if let frame, frame.width > 0, frame.height > 0 {
            if let old = reported[id], old.inSheet == inSheet, old.rect.isClose(to: frame) { return }
            reported[id] = Reported(rect: frame, inSheet: inSheet)
        } else {
            // Only whoever reported it takes it back: a screen that goes while another with the
            // same anchor has just arrived must not erase the arrival.
            guard let old = reported[id], old.inSheet == inSheet else { return }
            reported[id] = nil
        }

        guard let tour, index < tour.steps.count else { return }
        let current = tour.steps[index]

        // A `.navigates` step ends when the next step's control shows up: the link that was
        // tapped pushed the screen that has it. This is the way a `NavigationLink` is observed
        // without a gesture on it.
        if frame != nil, current.advance == .navigates,
           index + 1 < tour.steps.count, tour.steps[index + 1].anchor == id {
            next(navigate: false)
            return
        }
        if id == current.anchor { objectWillChange.send() }
    }
}

// MARK: - The overlay

/// The root of the tour: draws it over the whole app.
struct TourHost<Content: View>: View {
    @ObservedObject var controller: TourController
    let selectTab: (RootTab) -> Void
    @ViewBuilder var content: () -> Content

    var body: some View {
        content()
            .tourOverlay(inSheet: false)
            .onAppear { controller.selectTab = selectTab }
    }
}

struct TourOverlay: ViewModifier {
    @ObservedObject var controller: TourController
    let inSheet: Bool

    /// Long enough for a route change or a list to arrive, short enough not to feel stuck.
    private let findTimeout: TimeInterval = 2.5

    @State private var lost = false

    func body(content: Content) -> some View {
        content.overlay {
            GeometryReader { proxy in
                if let tour = controller.tour, let step = controller.step {
                    let origin = proxy.frame(in: .global).origin
                    let rect = controller.frame(for: step.anchor, inSheet: inSheet)
                        .map { $0.offsetBy(dx: -origin.x, dy: -origin.y) }
                    // A sheet draws only what is in it, and never the "cannot find it" card: that
                    // one belongs to the root, which is the only overlay that can see the whole
                    // screen.
                    if rect != nil || !inSheet {
                        overlay(tour: tour, step: step, rect: rect, height: proxy.size.height)
                    }
                }
            }
            .ignoresSafeArea()
        }
    }

    @ViewBuilder
    private func overlay(tour: Tour, step: TourStep, rect: CGRect?, height: CGFloat) -> some View {
        let counter = "\(controller.index + 1)/\(tour.steps.count)"
        let manual = step.advance == .manual
        // Below the target where there is room beneath it, above it otherwise. Without this the
        // caption for the amber create button — which lives in the bottom corner of every screen
        // in this app — is laid out past the bottom edge, where nobody can read it and where it
        // sits over the button it is about. The website flips it the same way.
        let below = rect.map { $0.maxY + 170 < height } ?? true

        ZStack(alignment: .topLeading) {
            if let rect {
                // The shade, with the control cut out of it. `allowsHitTesting(false)` is what
                // keeps the button underneath a button.
                Color.black.opacity(0.7)
                    .reverseMask {
                        RoundedRectangle(cornerRadius: 10)
                            .frame(width: rect.width + 12, height: rect.height + 12)
                            .position(x: rect.midX, y: rect.midY)
                    }
                    .allowsHitTesting(false)

                RoundedRectangle(cornerRadius: 10)
                    .stroke(Color.hpAmber, lineWidth: 2)
                    .frame(width: rect.width + 12, height: rect.height + 12)
                    .position(x: rect.midX, y: rect.midY)
                    .allowsHitTesting(false)

                card(text: NSLocalizedString(step.textKey, comment: ""),
                     counter: counter,
                     nextLabel: "tour.next",
                     onNext: manual ? { controller.next() } : nil)
                    .padding(.horizontal, 12)
                    .frame(maxWidth: .infinity,
                           maxHeight: .infinity,
                           alignment: below ? .topLeading : .bottomLeading)
                    .padding(below ? .top : .bottom,
                             below ? rect.maxY + 12 : height - rect.minY + 12)
            } else {
                // Not a dark screen with nothing lit. Either we are still looking, or we have
                // given up and say so.
                VStack {
                    Spacer()
                    card(text: NSLocalizedString(lost ? "tour.lost" : step.textKey, comment: ""),
                         counter: counter,
                         nextLabel: lost ? "tour.skipStep" : "tour.next",
                         onNext: (lost && controller.index + 1 < tour.steps.count) || (!lost && manual)
                            ? { controller.next() } : nil)
                        .padding(.horizontal, 16)
                        // Above the tab bar, not over it: the beekeeper may need it to get to
                        // the screen the step belongs to.
                        .padding(.bottom, 100)
                }
            }
        }
        // Only the branch above reads `lost`, and that branch only exists while the anchor has
        // not reported itself -- so this can simply time out. If the control arrives first, the
        // lit branch takes over and nobody ever sees the sentence.
        .task(id: "\(step.anchor)-\(controller.index)") {
            lost = false
            try? await Task.sleep(nanoseconds: UInt64(findTimeout * 1_000_000_000))
            lost = true
        }
    }

    private func card(text: String, counter: String, nextLabel: String,
                      onNext: (() -> Void)?) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(text)
                .font(.dmSans(15, relativeTo: .body))
                .foregroundColor(.hpStone900)
                .fixedSize(horizontal: false, vertical: true)
                .accessibilityIdentifier("tourText")
            HStack {
                Text(counter)
                    .font(.dmSans(12, relativeTo: .caption))
                    .foregroundColor(.hpStone500)
                    .accessibilityHidden(true)
                Spacer()
                if let onNext {
                    Button(NSLocalizedString(nextLabel, comment: ""), action: onNext)
                        .font(.dmSans(15, weight: .bold, relativeTo: .body))
                        .accessibilityIdentifier("tourNext")
                }
                Button(NSLocalizedString("tour.close", comment: "")) { controller.stop() }
                    .font(.dmSans(15, relativeTo: .body))
                    .foregroundColor(.hpStone500)
                    .accessibilityIdentifier("tourStop")
            }
        }
        .padding(16)
        .background(Color.white)
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .shadow(radius: 12, y: 4)
        // No identifier on the card itself. One here does not make a container element with that
        // name — it is stamped onto every child instead, overwriting `tourText` and `tourStop`
        // and leaving nothing for `app.otherElements` to find. The same trap as putting an
        // identifier on a stack and losing its buttons; a test asks for `tourText`.
    }
}

private extension View {
    /// The inverse of `.mask`: keeps everything *except* the given shape.
    func reverseMask<Mask: View>(@ViewBuilder _ mask: () -> Mask) -> some View {
        self.mask {
            Rectangle()
                .overlay(alignment: .topLeading) {
                    mask().blendMode(.destinationOut)
                }
                .compositingGroup()
        }
    }
}
