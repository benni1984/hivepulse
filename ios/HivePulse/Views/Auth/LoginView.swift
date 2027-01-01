import SwiftUI
import SafariServices

// MARK: - SFSafariViewController wrapper

struct SafariView: UIViewControllerRepresentable {
    let url: URL
    func makeUIViewController(context: Context) -> SFSafariViewController {
        SFSafariViewController(url: url)
    }
    func updateUIViewController(_ uiViewController: SFSafariViewController, context: Context) {}
}

struct LoginView: View {
    @EnvironmentObject var authVM: AuthViewModel
    /// Set when the form lies over the app (after an expired session), so it can be put away.
    private let onCancel: (() -> Void)?
    @State private var email = ""
    @State private var password = ""
    @State private var showRegister = false
    @State private var showForgotPassword = false
    @State private var showEmailForm = false
    /// Tucked away only when there is something better on offer. With no provider the form
    /// is the only way in, and hiding it behind a tap would be absurd.
    private var providerOnOffer: Bool { authVM.appleSignInAvailable || authVM.googleSignInAvailable }

    /// Only once the server has answered: before that the form must not appear, or it shows for
    /// an instant and folds away when a provider turns up.
    private var emailFormVisible: Bool {
        showEmailForm || (authVM.providersLoaded && !providerOnOffer)
    }

    // Written out: with private state the memberwise initializer would be private too.
    init(onCancel: (() -> Void)? = nil) {
        self.onCancel = onCancel
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                loginCard
                    .padding(.horizontal, 20)
                    .padding(.top, 16)
                    .padding(.bottom, 32)
            }
            .background(Color.hpStone50.ignoresSafeArea())
            .toolbar {
                if let onCancel {
                    ToolbarItem(placement: .cancellationAction) {
                        Button(NSLocalizedString("action.cancel", comment: ""), action: onCancel)
                    }
                }
            }
            .navigationDestination(isPresented: $showRegister) {
                RegisterView().environmentObject(authVM)
            }
            .sheet(isPresented: $showForgotPassword) {
                ForgotPasswordView(email: email)
            }
        }
    }

    /// White card on stone-50 — same composition as the web and Android sign-in screens.
    private var loginCard: some View {
        VStack(spacing: 0) {
            HivePulseLogo(size: 56)

            HivePulseWordmark(size: 28)
                .padding(.top, 12)

            Text(NSLocalizedString("login.subtitle", comment: ""))
                .font(.dmSans(15, relativeTo: .subheadline))
                .foregroundColor(.hpStone500)
                .multilineTextAlignment(.center)
                .padding(.top, 4)


            if let error = authVM.errorMessage {
                ErrorBanner(message: error) { authVM.errorMessage = nil }
                    .padding(.top, 12)
            }



            if authVM.appleSignInAvailable {
                AppleSignInButton()
                    .padding(.top, 22)
            }

            if authVM.googleSignInAvailable {
                GoogleSignInButton()
                    .padding(.top, authVM.appleSignInAvailable ? 10 : 22)
            }

            if authVM.appleSignInAvailable || authVM.googleSignInAvailable {
                HStack(spacing: 10) {
                    Rectangle().fill(Color.hpStone200).frame(height: 1)
                    Text(NSLocalizedString("label.or", comment: ""))
                        .font(.dmSans(13, relativeTo: .footnote))
                        .foregroundColor(.hpStone500)
                    Rectangle().fill(Color.hpStone200).frame(height: 1)
                }
                .padding(.top, 16)
            }

            if authVM.providersLoaded && providerOnOffer && !showEmailForm {
                Button(NSLocalizedString("action.signInWithEmail", comment: "")) {
                    showEmailForm = true
                }
                .font(.dmSans(14, relativeTo: .subheadline))
                .foregroundColor(.hpStone500)
                .underline()
                .accessibilityIdentifier("emailSignInToggle")
                .padding(.top, 14)
            }

            if emailFormVisible {
                VStack(spacing: 12) {
                    TextField(NSLocalizedString("field.email", comment: ""), text: $email)
                        .keyboardType(.emailAddress)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .hpInputField()

                    SecureField(NSLocalizedString("field.password", comment: ""), text: $password)
                        .hpInputField()
                }
                .padding(.top, 22)
                Button {
                    Task { await authVM.login(email: email, password: password) }
                } label: {
                    HStack(spacing: 8) {
                        if authVM.isLoading { ProgressView().tint(Color.hpStone900) }
                        Text(NSLocalizedString("action.login", comment: ""))
                    }
                }
                .buttonStyle(HPPrimaryButtonStyle())
                .disabled(authVM.isLoading || email.isEmpty || password.isEmpty)
                .padding(.top, 16)
                Button(NSLocalizedString("action.forgotPassword", comment: "")) {
                    showForgotPassword = true
                }
                .font(.dmSans(14, relativeTo: .subheadline))
                .foregroundColor(.hpStone500)
                .padding(.top, 12)
            }

            Button(NSLocalizedString("action.register", comment: "")) {
                showRegister = true
            }
            .font(.dmSans(15, weight: .bold, relativeTo: .subheadline))
            .foregroundColor(.hpAmberDark)
            .padding(.top, 6)
        }
        .padding(24)
        .background(Color.white)
        .clipShape(RoundedRectangle(cornerRadius: 20, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 20, style: .continuous).stroke(Color.hpStone200, lineWidth: 1))
        .shadow(color: Color.black.opacity(0.06), radius: 16, x: 0, y: 6)
        .task { await authVM.loadSignInProviders() }
    }
}
