import XCTest
@testable import HivePulse

/// The sample data of the store pictures in the reader's language, and the singular of a hive
/// count (#710, #713).
final class StoreTextTests: XCTestCase {

    func test_theSampleDataIsTranslatedForEveryStoreLanguage() {
        for language in ["de", "fr", "es", "pl"] {
            let body = MockStoreText.localize(#"{"name":"Meadow","product":"Oxalic acid trickling"}"#,
                                              language: language)
            XCTAssertFalse(body.contains("Meadow"), language)
            XCTAssertFalse(body.contains("Oxalic"), language)
        }
    }

    func test_englishStaysAsWritten() {
        let body = #"{"name":"Meadow"}"#
        XCTAssertEqual(MockStoreText.localize(body, language: "en-GB"), body)
    }

    func test_everyRowHasFourLanguages() {
        for row in MockStoreText.table {
            XCTAssertEqual(row.1.count, 4, row.0)
        }
    }

    func test_oneHiveIsNotHives() throws {
        let path = try XCTUnwrap(Bundle.main.path(forResource: "en", ofType: "lproj"))
        let english = try XCTUnwrap(Bundle(path: path))
        XCTAssertEqual(hiveCountText(1, bundle: english), "1 hive")
        XCTAssertEqual(hiveCountText(2, bundle: english), "2 hives")
    }
}
