import Foundation

/// One text of a news entry in one language.
struct NewsTextOut: Codable, Equatable {
    var title: String = ""
    var body: String = ""
}

/// An entry of `GET /public/news` (#736). All five languages arrive together; the app picks one
/// with `NewsLogic.text(for:language:)`.
struct NewsEntryOut: Codable, Equatable, Identifiable {
    let id: String
    let date: String
    let tag: String
    var important: Bool = false
    var text: [String: NewsTextOut] = [:]

    init(id: String, date: String, tag: String, important: Bool = false, text: [String: NewsTextOut] = [:]) {
        self.id = id; self.date = date; self.tag = tag; self.important = important; self.text = text
    }

    // An older server has no `important`; a missing field is an ordinary entry.
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        id = try c.decode(String.self, forKey: .id)
        date = try c.decode(String.self, forKey: .date)
        tag = try c.decode(String.self, forKey: .tag)
        important = try c.decodeIfPresent(Bool.self, forKey: .important) ?? false
        text = try c.decodeIfPresent([String: NewsTextOut].self, forKey: .text) ?? [:]
    }

    private enum CodingKeys: String, CodingKey { case id, date, tag, important, text }
}
