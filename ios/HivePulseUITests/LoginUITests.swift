import XCTest

final class LoginUITests: XCTestCase {

    private var app: XCUIApplication!

    override func setUp() {
        super.setUp()
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments = ["-resetKeychain"]
        app.launch()
        // The form appears once the app has heard from the server which sign-ins it offers,
        // so it is no longer there at launch. Waiting here, once, instead of in every test.
        XCTAssertTrue(app.textFields["Email"].appears(within: 10))
    }

    override func tearDown() {
        app.terminate()
        super.tearDown()
    }

    /// The login screen as it comes up (#797); each section is named in the log.
    func test_loginScreen_fieldsButtonStatesAndTheWayToRegister() {
        section("email and password fields") {
            XCTAssertTrue(app.textFields["Email"].exists)
            XCTAssertTrue(app.secureTextFields["Password"].exists)
        }

        section("disabled while empty") {
            let btn = app.buttons["Log In"]
            XCTAssertTrue(btn.exists)
            XCTAssertFalse(btn.isEnabled)
        }

        section("create account link") {
            XCTAssertTrue(app.buttons["Create an account"].exists)
        }

        section("forgot password button") {
            XCTAssertTrue(app.buttons["Forgot password?"].appears(within: 5))
        }
    }

    func test_loginScreen_loginButtonEnabledWhenBothFieldsFilled() {
        app.textFields["Email"].tap()
        app.textFields["Email"].typeText("test@example.com")
        app.secureTextFields["Password"].tap()
        app.secureTextFields["Password"].typeText("password123")
        XCTAssertTrue(app.buttons["Log In"].isEnabled)
    }

    func test_loginScreen_loginButtonDisabledWithOnlyEmail() {
        app.textFields["Email"].tap()
        app.textFields["Email"].typeText("test@example.com")
        XCTAssertFalse(app.buttons["Log In"].isEnabled)
    }

    func test_loginScreen_createAccountNavigatesToRegisterScreen() {
        app.buttons["Create an account"].tap()
        XCTAssertTrue(app.textFields["Name"].appears(within: 5))
    }
}
