import SwiftUI

/// Says why nothing new arrives, and is the way back in (#882).
struct SessionExpiredBanner: View {
    let onSignIn: () -> Void

    var body: some View {
        HStack(spacing: 12) {
            Text(NSLocalizedString("session.expiredBanner", comment: ""))
                .font(.dmSans(14))
                .frame(maxWidth: .infinity, alignment: .leading)
                .accessibilityIdentifier("sessionExpired")
            Button(NSLocalizedString("action.login", comment: ""), action: onSignIn)
                .font(.dmSans(15, weight: .medium))
                .accessibilityIdentifier("sessionSignIn")
        }
        .padding(12)
        .background(Color.hpAmber.opacity(0.18), in: RoundedRectangle(cornerRadius: 12))
        .padding(.horizontal, 16)
        .padding(.vertical, 8)
    }
}
