import SwiftUI

// MARK: - Logo

/// Amber hex badge with honeycomb cells and a stats sparkline — same drawing as the web
/// `#s-hivepulse` symbol and Android's ic_hivepulse (44×44 viewBox).
struct HivePulseLogo: View {
    var size: CGFloat = 48

    var body: some View {
        Canvas { context, canvasSize in
            let s = canvasSize.width / 44

            func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x * s, y: y * s) }

            func polygon(_ points: [(CGFloat, CGFloat)]) -> Path {
                var path = Path()
                path.move(to: point(points[0].0, points[0].1))
                for p in points.dropFirst() { path.addLine(to: point(p.0, p.1)) }
                path.closeSubpath()
                return path
            }

            context.fill(
                polygon([(22, 2), (39.12, 12), (39.12, 32), (22, 42), (4.88, 32), (4.88, 12)]),
                with: .color(Color.hpAmber)
            )
            context.stroke(
                polygon([(22, 4.5), (37, 13.5), (37, 30.5), (22, 39.5), (7, 30.5), (7, 13.5)]),
                with: .color(Color.white.opacity(0.12)),
                lineWidth: 1 * s
            )

            let cells: [[(CGFloat, CGFloat)]] = [
                [(22, 11), (26.76, 13.75), (26.76, 19.25), (22, 22), (17.24, 19.25), (17.24, 13.75)],
                [(17.24, 19.25), (22, 22), (22, 27.5), (17.24, 30.25), (12.48, 27.5), (12.48, 22)],
                [(26.76, 19.25), (31.52, 22), (31.52, 27.5), (26.76, 30.25), (22, 27.5), (22, 22)],
            ]
            for cell in cells {
                let path = polygon(cell)
                context.fill(path, with: .color(Color.white.opacity(0.18)))
                context.stroke(path, with: .color(Color.white), style: StrokeStyle(lineWidth: 1.4 * s, lineJoin: .round))
            }

            var spark = Path()
            spark.move(to: point(6, 27))
            spark.addCurve(to: point(20, 25), control1: point(12, 27), control2: point(15, 24))
            spark.addCurve(to: point(31, 15), control1: point(25, 26), control2: point(27, 17))
            spark.addCurve(to: point(36.5, 13.5), control1: point(34, 14), control2: point(36.5, 13.5))
            context.stroke(
                spark,
                with: .color(Color.white.opacity(0.9)),
                style: StrokeStyle(lineWidth: 1.5 * s, lineCap: .round, lineJoin: .round)
            )
            context.fill(
                Path(ellipseIn: CGRect(x: 4.5 * s, y: 25.5 * s, width: 3 * s, height: 3 * s)),
                with: .color(Color.white.opacity(0.55))
            )
        }
        .frame(width: size, height: size)
        .accessibilityHidden(true)
    }
}

/// "Hive" + amber "Pulse" — always one word, capital H and P.
struct HivePulseWordmark: View {
    var size: CGFloat = 28

    var body: some View {
        (Text("Hive").foregroundColor(.hpStone900) + Text("Pulse").foregroundColor(.hpAmber))
            .font(.dmSans(size, weight: .extraBold, relativeTo: .largeTitle))
            .accessibilityLabel("HivePulse")
    }
}

// MARK: - Buttons

/// Amber call-to-action, 52pt tall (glove-friendly), dark text for contrast on amber.
struct HPPrimaryButtonStyle: ButtonStyle {
    /// What a label that is pushed apart by a `Spacer` has to be inset by, so that it does not
    /// stand on the edge of the amber rectangle.
    ///
    /// The style itself does not apply it, and that is deliberate: every other primary button in
    /// the app centres a single label, where the full-width frame below is inset enough by
    /// itself, and two of them share one row in `FeedbackPromptCard`, where 24 points on each
    /// side would start wrapping translations. Only the paywall's offer button has a title on
    /// one side and a price on the other, so it is the one that reaches for this -- and the next
    /// button built that way should reach for it too rather than invent a number.
    ///
    /// 24 is Material's `ButtonDefaults.ContentPadding`, which is what Android's offer button
    /// gets without asking. That is the whole reason the two paywalls looked different: the
    /// iPhone was the only one with nothing.
    static let spacedLabelInset: CGFloat = 24

    @Environment(\.isEnabled) private var isEnabled

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.dmSans(16, weight: .bold, relativeTo: .headline))
            .foregroundColor(.hpStone900)
            .frame(maxWidth: .infinity, minHeight: 52)
            .background(configuration.isPressed ? Color.hpAmberDark : Color.hpAmber)
            .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
            .opacity(isEnabled ? 1 : 0.45)
    }
}

// MARK: - Cards, inputs, backgrounds

extension View {
    /// White card with a stone-200 hairline border and 16pt corners.
    func hpCard(padding: CGFloat = 16, alignment: Alignment = .leading) -> some View {
        self
            .padding(padding)
            .frame(maxWidth: .infinity, alignment: alignment)
            .background(Color.white)
            .clipShape(RoundedRectangle(cornerRadius: 16, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 16, style: .continuous).stroke(Color.hpStone200, lineWidth: 1))
    }

    /// Text input look used on the auth screens.
    func hpInputField() -> some View {
        self
            .font(.dmSans(16))
            // Explicit text colour: the field background is always white, so system label colours
            // (white in Dark Mode) would make typed text invisible.
            .foregroundColor(.hpStone900)
            .tint(.hpAmberDark)
            .padding(.horizontal, 14)
            .frame(minHeight: 50)
            .background(Color.white)
            .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 12, style: .continuous).stroke(Color.hpStone200, lineWidth: 1))
    }

    /// Stone-50 page background behind lists, forms and scroll views.
    func hpScreenBackground() -> some View {
        self
            .scrollContentBackground(.hidden)
            .background(Color.hpStone50.ignoresSafeArea())
    }

    /// The amber "create something" button at the bottom right, as on Android (a floating action button with a
    /// label). Every screen that creates something has this one instead of a plus in the toolbar.
    /// `tourAnchor` marks this button as something a guided tour can point at (#449). Every
    /// "create" in this app is this button, so the anchor belongs here and not at five call
    /// sites.
    func hpFloatingButton(_ title: String, identifier: String, isVisible: Bool = true,
                          tourAnchor: String? = nil,
                          action: @escaping () -> Void) -> some View {
        self
            // Leaves room under the button for the last row.
            .contentMargins(.bottom, 88, for: .scrollContent)
            // While a screen loads, its content is just a small spinner, and an overlay lines up with
            // the view it is on: the button sat next to the spinner in the middle of the screen.
            // Giving the view the whole area first keeps the button in the corner at every moment.
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .overlay(alignment: .bottomTrailing) {
                if isVisible {
                Button(action: action) {
                    Label(title, systemImage: "plus")
                        .font(.dmSans(16, weight: .bold, relativeTo: .headline))
                        .foregroundColor(.hpStone900)
                        .padding(.horizontal, 20).padding(.vertical, 14)
                        .background(Color.hpAmber)
                        .clipShape(Capsule())
                        .shadow(color: .black.opacity(0.2), radius: 4, y: 2)
                }
                // The anchor goes on the button itself, before the padding: the lit rectangle is
                // the anchored view's bounds, and with the padding inside it the hole was 32 pt
                // bigger than the button and ran off the edge of the screen.
                .modifier(OptionalTourAnchor(id: tourAnchor))
                .padding(16)
                .accessibilityIdentifier(identifier)
                }
            }
    }
}

// MARK: - Stat pill

/// Two-row stat pill: label + tinted icon, then the big number (same layout as web `.dash-stat-pill`).
struct HPStatPill: View {
    let label: String
    let value: String
    let systemImage: String
    var iconColor: Color = .hpAmberDark

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(alignment: .top, spacing: 4) {
                Text(label)
                    .font(.dmSans(12, weight: .medium, relativeTo: .caption))
                    .foregroundColor(.hpStone500)
                    .lineLimit(2)
                    .minimumScaleFactor(0.8)
                Spacer(minLength: 4)
                Image(systemName: systemImage)
                    .font(.system(size: 12, weight: .semibold))
                    .foregroundColor(iconColor)
                    .frame(width: 24, height: 24)
                    .background(iconColor.opacity(0.15))
                    .clipShape(RoundedRectangle(cornerRadius: 6, style: .continuous))
                    .accessibilityHidden(true)
            }
            Text(value)
                .font(.dmSans(24, weight: .bold, relativeTo: .title2))
                .foregroundColor(.hpStone900)
        }
        .hpCard(padding: 12)
    }
}

/// Applies `.tourAnchor` only where there is one, so a control with no tour stays untouched.
struct OptionalTourAnchor: ViewModifier {
    let id: String?
    var observesTap: Bool = true

    func body(content: Content) -> some View {
        if let id {
            content.tourAnchor(id, observesTap: observesTap)
        } else {
            content
        }
    }
}
