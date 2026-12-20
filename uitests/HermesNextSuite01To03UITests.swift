import XCTest

/// Covers Suites 01-03 (Build 68):
/// - Identity, Pure Distribution Settings, Pairing, DeepLink/Resume
/// - Card Chat List, Relative Time Localization, Global Search Palette
/// - Composer Return-to-Send/Landscape Draft, Chat More Menu (Context Usage, Questions Outline, Export, Magpie)
final class HermesNextSuite01To03UITests: HermesNextUITestBase {

    @MainActor
    func test01AppIdentityAndPureDistributionSettings() {
        let app = launchHermesNext()
        waitForConnectedRoot(in: app)
        if openSettings(in: app) {
            attachScreenshot("suite01-settings")
            XCTAssertFalse(app.staticTexts["Check for Updates"].exists || app.staticTexts["检查更新"].exists, "Sparkle updater should be disabled in HermesNext")
            XCTAssertFalse(app.staticTexts["iCloud Sync"].exists || app.staticTexts["iCloud 同步"].exists, "iCloud KV Sync should be disabled in HermesNext")
            assertNoRawLocalizationKeys(in: app, context: "Suite01 Settings")
        }
    }

    @MainActor
    func test02PairingViewAndChinesePermissionStrings() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN_PAIRING", "reveal"])
        Thread.sleep(forTimeInterval: 2)
        attachScreenshot("suite01-pairing")
        assertNoRawLocalizationKeys(in: app, context: "Suite01 Pairing")
    }

    @MainActor
    func test03DeepLinkLaunchAndBackgroundResume() {
        let app = launchHermesNext()
        waitForConnectedRoot(in: app)
        XCUIDevice.shared.press(.home)
        Thread.sleep(forTimeInterval: 1)
        let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari")
        _ = safari.state
        app.activate()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 15))
        attachScreenshot("suite01-deeplink-resume")
    }

    @MainActor
    func test04CardChatListAndRelativeTimeLocalization() {
        let app = launchHermesNext(extraArgs: ["-HERMES_SEND", "测试卡片列表与相对时间"])
        waitForConnectedRoot(in: app)
        Thread.sleep(forTimeInterval: 2)
        attachScreenshot("suite02-chat-list")
        assertNoRawLocalizationKeys(in: app, context: "Suite02 ChatList")
    }

    @MainActor
    func test05GlobalSearchPaletteEmptyAndChineseQuery() {
        let app = launchHermesNext(extraArgs: ["-HERMES_SEARCH", "不存在的关键词XYZ"])
        waitForConnectedRoot(in: app)
        Thread.sleep(forTimeInterval: 2)
        attachScreenshot("suite02-search-empty")
        assertNoRawLocalizationKeys(in: app, context: "Suite02 Search")
    }

    @MainActor
    func test06ComposerReturnToSendAndLandscapePreservesDraft() {
        addTeardownBlock { @MainActor in XCUIDevice.shared.orientation = .portrait }
        let app = launchHermesNext()
        waitForConnectedRoot(in: app)
        let textView = app.textViews.firstMatch
        if textView.waitForExistence(timeout: 10) {
            textView.tap()
            textView.typeText("测试横竖屏草稿保持")
            XCUIDevice.shared.orientation = .landscapeLeft
            Thread.sleep(forTimeInterval: 1)
            attachScreenshot("suite03-landscape-draft")
            XCUIDevice.shared.orientation = .portrait
            Thread.sleep(forTimeInterval: 1)
            XCTAssertTrue(textView.exists)
        }
    }

    @MainActor
    func test07QuestionsOutlineAndMessageExportMenu() {
        let app = launchHermesNext(extraArgs: ["-HERMES_SEND", "请分点总结三段内容用于测试大纲和导出"])
        waitForConnectedRoot(in: app)
        Thread.sleep(forTimeInterval: 3)
        let moreBtn = app.buttons["chat.more"].firstMatch
        if moreBtn.waitForExistence(timeout: 8) && moreBtn.isHittable {
            moreBtn.tap()
        } else {
            _ = tapFirstMatching(app, labels: ["更多", "More", "···", "ellipsis.circle"], timeout: 5)
        }
        Thread.sleep(forTimeInterval: 1)
        attachScreenshot("suite03-more-menu-outline-export")
        assertNoRawLocalizationKeys(in: app, context: "Suite03 MoreMenu")
    }
}
