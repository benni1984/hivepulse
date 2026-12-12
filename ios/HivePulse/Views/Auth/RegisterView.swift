import SwiftUI

struct RegisterView: View {
    @EnvironmentObject var authVM: AuthViewModel
    @Environment(\.dismiss) var dismiss
    @State private var name = ""
    @State private var email = ""
    @State private var password = ""
    // The language the app is shown in is the one a new account most likely wants its e-mails in.
    @State private var locale = AppLanguage.effective(profileLocale: nil)

    private var canSubmit: Bool {
        !authVM.isLoading && !name.isEmpty && !email.isEmpty && password.count >= 8
    }

    var body: some View {
        Form {
            Section(NSLocalizedString("section.profile", comment: "")) {
                TextField(NSLocalizedString("field.name", comment: ""), text: $name)
                TextField(NSLocalizedString("field.email", comment: ""), text: $email)
                    .keyboardType(.emailAddress)
                    .autocapitalization(.none)
                SecureField(NSLocalizedString("field.password", comment: ""), text: $password)
            }

            Section(NSLocalizedString("section.language", comment: "")) {
                Picker(NSLocalizedString("field.language", comment: ""), selection: $locale) {
                    ForEach(AppLanguage.pickerOptions, id: \.code) { option in
                        Text(option.name).tag(option.code)
                    }
                }
            }

            if let error = authVM.errorMessage {
                Section {
                    ErrorBanner(message: error) { authVM.errorMessage = nil }
                }
                .listRowBackground(Color.clear)
                .listRowInsets(.init())
            }

            Section {
                Button {
                    Task { await authVM.register(email: email, password: password, name: name, locale: locale) }
                } label: {
                    HStack {
                        Spacer()
                        if authVM.isLoading { ProgressView().tint(Color.hpStone900) }
                        Text(NSLocalizedString("action.createAccount", comment: ""))
                            .font(.dmSans(16, weight: .bold, relativeTo: .headline))
                            .foregroundColor(.hpStone900)
                        Spacer()
                    }
                }
                .disabled(!canSubmit)
                .listRowBackground(canSubmit ? Color.hpAmber : Color.hpAmber.opacity(0.35))
            }
        }
        .navigationTitle(NSLocalizedString("screen.register", comment: ""))
        .hpScreenBackground()
    }
}
