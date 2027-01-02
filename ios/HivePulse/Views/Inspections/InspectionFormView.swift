import SwiftUI

enum InspectionFormMode {
    case create
    case edit(InspectionOut)
}

struct InspectionFormView: View {
    let hiveId: String
    let apiaryId: String
    let mode: InspectionFormMode
    /// The visits before this one, newest first. Gives a new inspection its "Earlier visits" page;
    /// empty (and for an edit) means the form stands alone.
    var history: [InspectionOut] = []
    let onSave: (InspectionCreateRequest) async throws -> Void

    @State private var page: InspectionFormPage = .now
    @Environment(\.dismiss) var dismiss
    @State private var date = Date()
    @State private var queenSeen: Bool? = nil
    @State private var queenColor: String? = nil
    @State private var broodFrames: Int? = nil
    @State private var honeyFrames: Int? = nil
    @State private var mood: String? = nil
    @State private var populationStrength: Int? = nil
    @State private var varroaLevel: Int? = nil
    @State private var swarmCellsSeen: Bool? = nil
    @State private var treatmentApplied = ""
    @State private var feedingDone: Bool? = nil
    @State private var feedingType = ""
    @State private var weightKg = ""
    @State private var notes = ""
    @State private var isSaving = false
    @State private var errorMessage: String?
    @State private var fieldDefs: [FieldDefinitionOut] = []
    @State private var customValues: [String: String] = [:]   // keyed by FieldDefinitionOut.id

    private let apiaryService = ApiaryService()
    private let moods = ["calm", "nervous", "aggressive"]
    private let dateFormatter: DateFormatter = {
        let f = DateFormatter()
        f.dateFormat = "yyyy-MM-dd"
        return f
    }()

    var body: some View {
        NavigationStack {
            InspectionHistoryPager(history: history, page: $page) {
            Form {
                Section(NSLocalizedString("section.date", comment: "")) {
                    // A visit cannot have happened tomorrow. The same bound MoveScreens already
                    // had, and the server now refuses the rest (#446) — but a picker that cannot
                    // offer the day is better than a refusal after a round trip.
                    DatePicker(NSLocalizedString("field.date", comment: ""), selection: $date,
                               in: ...Date(), displayedComponents: .date)
                }

                Section(NSLocalizedString("section.queen", comment: "")) {
                    OptionalToggle(label: NSLocalizedString("field.queenSeen", comment: ""), value: $queenSeen)

                    if queenSeen == true {
                        QueenColorDots(selection: $queenColor)
                    }
                }

                Section(NSLocalizedString("section.frames", comment: "")) {
                    NumberChoiceGrid(label: NSLocalizedString("field.broodFrames", comment: ""),
                                     range: 0...10, value: $broodFrames, identifierPrefix: "broodFrames")
                    NumberChoiceGrid(label: NSLocalizedString("field.honeyFrames", comment: ""),
                                     range: 0...10, value: $honeyFrames, identifierPrefix: "honeyFrames")
                }

                Section(NSLocalizedString("section.colony", comment: "")) {
                    Picker(NSLocalizedString("field.mood", comment: ""), selection: Binding(
                        get: { mood ?? "" },
                        set: { mood = $0.isEmpty ? nil : $0 }
                    )) {
                        Text(NSLocalizedString("label.notRecorded", comment: "")).tag("")
                        ForEach(moods, id: \.self) { m in
                            Text(NSLocalizedString("mood.\(m)", comment: "")).tag(m)
                        }
                    }

                    ScaleChoice(label: NSLocalizedString("field.populationStrength", comment: ""),
                                options: InspectionScale.strengthLevels,
                                title: InspectionScale.strengthLabel,
                                value: $populationStrength,
                                identifier: "populationStrengthPicker")
                    OptionalToggle(label: NSLocalizedString("field.swarmCellsSeen", comment: ""), value: $swarmCellsSeen)
                }

                Section(NSLocalizedString("section.varroa", comment: "")) {
                    ScaleChoice(label: NSLocalizedString("field.varroaLevel", comment: ""),
                                options: InspectionScale.varroaLevels,
                                title: InspectionScale.varroaLabel,
                                value: $varroaLevel,
                                identifier: "varroaLevelPicker")
                }

                Section(NSLocalizedString("section.treatment", comment: "")) {
                    TextField(NSLocalizedString("field.treatmentApplied", comment: ""), text: $treatmentApplied)
                    OptionalToggle(label: NSLocalizedString("field.feedingDone", comment: ""), value: $feedingDone)
                    if feedingDone == true {
                        Picker(NSLocalizedString("field.feedingType", comment: ""), selection: $feedingType) {
                            Text(NSLocalizedString("label.notRecorded", comment: "")).tag("")
                            // A value typed into an older build stays selectable, so saving does not drop it.
                            if !feedingType.isEmpty && !FeedingType.all.contains(feedingType) {
                                Text(feedingType).tag(feedingType)
                            }
                            ForEach(FeedingType.all, id: \.self) { Text(FeedingType.label($0)).tag($0) }
                        }
                        .accessibilityIdentifier("feedingTypePicker")
                    }
                }

                Section(NSLocalizedString("section.weight", comment: "")) {
                    HStack {
                        TextField(NSLocalizedString("field.weightKg", comment: ""), text: $weightKg)
                            .keyboardType(.decimalPad)
                        // Typing decimals with gloves on is awkward — same reasoning as the frame steppers.
                        Stepper("", onIncrement: { adjustWeight(by: 0.5) },
                                    onDecrement: { adjustWeight(by: -0.5) })
                            .labelsHidden()
                    }
                }

                Section(NSLocalizedString("section.notes", comment: "")) {
                    TextField(NSLocalizedString("field.notes", comment: ""), text: $notes, axis: .vertical)
                        .lineLimit(4)
                }

                if !fieldDefs.isEmpty {
                    Section(NSLocalizedString("section.customFields", comment: "")) {
                        ForEach(fieldDefs) { def in
                            CustomFieldRow(def: def, value: binding(for: def))
                        }
                    }
                }

                if let err = errorMessage {
                    Section {
                        ErrorBanner(message: err) { errorMessage = nil }
                    }
                    .listRowBackground(Color.clear).listRowInsets(.init())
                }
            }
            }
            .navigationTitle(isEdit ? NSLocalizedString("action.editInspection", comment: "") : NSLocalizedString("action.newInspection", comment: ""))
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(NSLocalizedString("action.cancel", comment: "")) { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(NSLocalizedString("action.save", comment: "")) {
                        Task { await save() }
                    }
                    .disabled(isSaving)
                }
            }
            .task {
                await loadFieldDefs()
                prefill()
            }
        }
    }

    private func binding(for def: FieldDefinitionOut) -> Binding<String> {
        Binding(
            get: { customValues[def.id] ?? "" },
            set: { customValues[def.id] = $0 }
        )
    }

    private var isEdit: Bool {
        if case .edit = mode { return true }
        return false
    }

    private func loadFieldDefs() async {
        async let userDefs   = apiaryService.userFieldDefinitions()
        async let apiaryDefs = apiaryService.fieldDefinitions(apiaryId)
        let u = (try? await userDefs)   ?? []
        let a = (try? await apiaryDefs) ?? []
        fieldDefs = (u + a)
            .filter { $0.target == "inspection" }
            .sorted { $0.sortOrder < $1.sortOrder }
    }

    private func prefill() {
        guard case .edit(let i) = mode else { return }
        date = dateFormatter.date(from: i.date) ?? Date()
        queenSeen          = i.queenSeen
        queenColor         = i.queenColor
        broodFrames        = i.broodFrames
        honeyFrames        = i.honeyFrames
        mood               = i.mood
        populationStrength = i.populationStrength
        varroaLevel        = i.varroaLevel
        swarmCellsSeen     = i.swarmCellsSeen
        treatmentApplied   = i.treatmentApplied ?? ""
        feedingDone        = i.feedingDone
        feedingType        = i.feedingType ?? ""
        weightKg           = i.weightKg.map { String($0) } ?? ""
        notes              = i.notes ?? ""
        for (key, val) in i.customFields {
            // Find the definition whose name matches the stored key
            if let def = fieldDefs.first(where: { $0.name == key }) {
                customValues[def.id] = val.displayString
            }
        }
    }

    /// Steps the weight field in 0.5 kg increments, clamped at zero; an empty field starts from 0.
    /// Static so the arithmetic is unit-testable without building the view.
    static func steppedWeight(from text: String, by delta: Double) -> String {
        let current = Double(text.replacingOccurrences(of: ",", with: ".")) ?? 0
        let next = max(0, current + delta)
        return next == next.rounded() ? String(Int(next)) : String(format: "%.1f", next)
    }

    private func adjustWeight(by delta: Double) {
        weightKg = Self.steppedWeight(from: weightKg, by: delta)
    }

    private func save() async {
        isSaving = true
        var customFields: [String: JSONValue] = [:]
        for def in fieldDefs {
            let raw = customValues[def.id] ?? ""
            guard !raw.isEmpty else { continue }
            switch def.type {
            case "number":
                if let d = Double(raw) { customFields[def.name] = .double(d) }
            case "boolean":
                customFields[def.name] = .bool(raw == "true")
            default:
                customFields[def.name] = .string(raw)
            }
        }
        // Values of custom fields that did not load stay as they are.
        if case .edit(let stored) = mode {
            for (name, value) in stored.customFields where !fieldDefs.contains(where: { $0.name == name }) {
                customFields[name] = value
            }
        }
        let req = InspectionCreateRequest(
            date:               dateFormatter.string(from: date),
            queenSeen:          queenSeen,
            queenColor:         queenColor,
            broodFrames:        broodFrames,
            honeyFrames:        honeyFrames,
            mood:               mood,
            populationStrength: populationStrength,
            varroaLevel:        varroaLevel,
            swarmCellsSeen:     swarmCellsSeen,
            treatmentApplied:   treatmentApplied.isEmpty ? nil : treatmentApplied,
            feedingDone:        feedingDone,
            feedingType:        feedingType.isEmpty ? nil : feedingType,
            weightKg:           Double(weightKg),
            notes:              notes.isEmpty ? nil : notes,
            customFields:       customFields
        )
        do {
            try await onSave(req)
            dismiss()
        } catch {
            errorMessage = error.localizedDescription
        }
        isSaving = false
    }
}

// MARK: - Custom field row

private struct CustomFieldRow: View {
    let def: FieldDefinitionOut
    @Binding var value: String

    var body: some View {
        switch def.type {
        case "boolean":
            HStack {
                Text(def.name)
                Spacer()
                Menu {
                    Button("Yes")  { value = "true" }
                    Button("No")   { value = "false" }
                    Button(NSLocalizedString("label.notRecorded", comment: "")) { value = "" }
                } label: {
                    Text(value.isEmpty ? NSLocalizedString("label.notRecorded", comment: "") : (value == "true" ? "Yes" : "No"))
                        .foregroundColor(value.isEmpty ? .secondary : .primary)
                }
            }
        case "number":
            HStack {
                Text(def.name)
                Spacer()
                TextField("0", text: $value)
                    .keyboardType(.decimalPad)
                    .multilineTextAlignment(.trailing)
                    .frame(width: 100)
            }
        case "select":
            if !def.options.isEmpty {
                Picker(def.name, selection: $value) {
                    Text(NSLocalizedString("label.notRecorded", comment: "")).tag("")
                    ForEach(def.options, id: \.self) { opt in Text(opt).tag(opt) }
                }
            }
        default:
            TextField(def.name, text: $value, axis: def.type == "text" ? .vertical : .horizontal)
                .lineLimit(def.type == "text" ? 3 : 1)
        }
    }
}

// MARK: - Helper components

private struct OptionalToggle: View {
    let label: String
    @Binding var value: Bool?

    var body: some View {
        HStack {
            Text(label)
            Spacer()
            Menu {
                Button(NSLocalizedString("label.yes", comment: "")) { value = true }
                Button(NSLocalizedString("label.no", comment: ""))  { value = false }
                Button(NSLocalizedString("label.notRecorded", comment: "")) { value = nil }
            } label: {
                Text(value == nil ? NSLocalizedString("label.notRecorded", comment: "") : (value! ? NSLocalizedString("label.yes", comment: "") : NSLocalizedString("label.no", comment: "")))
                    .foregroundColor(value == nil ? .secondary : .primary)
            }
        }
    }
}

private struct OptionalIntField: View {
    let label: String
    @Binding var value: Int?

    var body: some View {
        HStack {
            Text(label)
            Spacer()
            TextField("0", value: $value, format: .number)
                .keyboardType(.numberPad)
                .multilineTextAlignment(.trailing)
                .frame(width: 80)
        }
    }
}
