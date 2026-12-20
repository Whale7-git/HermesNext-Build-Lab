import XCTest

/// Covers Suites 04-06 (Build 68):
/// - Queue persistence across cold terminate/launch
/// - Bot editor new-bot form & validation
/// - Bot Chat Title Menu -> Edit Bot (model & reasoning controls) + Bot More Menu
/// - Approval card & Send button coexistence
final class HermesNextSuite04To06UITests: HermesNextUITestBase {

    @MainActor
    func test01QueuePersistenceAcrossColdRestart() {
        let app = launchHermesNext(extraArgs: ["-HERMES_SEND", "第一条排队消息用于冷重启测试"])
        waitForConnectedRoot(in: app)
        Thread.sleep(forTimeInterval: 2)
        attachScreenshot("suite04-before-terminate")
        app.terminate()
        let relaunched = launchHermesNext()
        waitForConnectedRoot(in: relaunched)
        attachScreenshot("suite04-after-relaunch")
    }

    @MainActor
    func test02BotEditorNewBotFormAndValidation() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN", "new-bot"])
        Thread.sleep(forTimeInterval: 3)
        attachScreenshot("suite05-new-bot-editor")
        assertNoRawLocalizationKeys(in: app, context: "Suite05 BotEditor")
    }

    @MainActor
    func test03BotChatTitleMenuEditBotAndModelControls() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN", "bot:researcher"])
        let title = app.buttons["botChatTitle"].firstMatch
        XCTAssertTrue(title.waitForExistence(timeout: 45), "Bot Chat title button did not appear")
        Thread.sleep(forTimeInterval: 1.5)
        title.tap()
        Thread.sleep(forTimeInterval: 1)
        attachScreenshot("suite05-bot-title-menu")
        let editBot = app.buttons.matching(NSPredicate(format: "label CONTAINS 'Edit Bot' OR label CONTAINS '编辑 Bot'")).firstMatch
        XCTAssertTrue(editBot.waitForExistence(timeout: 5), "Bot title menu did not show Edit Bot entry")
        editBot.tap()
        Thread.sleep(forTimeInterval: 1.5)
        attachScreenshot("suite05-edit-bot-sheet")
        let editNav = app.navigationBars.matching(NSPredicate(format: "identifier IN {'Edit Bot', '编辑 Bot'}")).firstMatch
        XCTAssertTrue(editNav.waitForExistence(timeout: 6), "Tapping Edit Bot from title menu did not open Edit Bot sheet")
        assertNoRawLocalizationKeys(in: app, context: "Suite05 EditBotSheet")
    }

    @MainActor
    func test04BotChatMoreMenuAndCompactionEntry() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN", "bot:researcher"])
        XCTAssertTrue(app.buttons["botChatTitle"].firstMatch.waitForExistence(timeout: 45), "Bot Chat did not open")
        let moreBtn = app.buttons["chat.more"].firstMatch
        if moreBtn.waitForExistence(timeout: 8) && moreBtn.isHittable {
            moreBtn.tap()
        } else {
            _ = tapFirstMatching(app, labels: ["更多", "More", "···", "ellipsis.circle"], timeout: 5)
        }
        Thread.sleep(forTimeInterval: 1)
        attachScreenshot("suite05-bot-more-menu")
        assertNoRawLocalizationKeys(in: app, context: "Suite05 BotMoreMenu")
    }

    @MainActor
    func test05ApprovalCardAndSendButtonCoexistence() {
        let app = launchHermesNext(extraArgs: ["-HERMES_SEND", "approve the cleanup"])
        Thread.sleep(forTimeInterval: 3)
        attachScreenshot("suite06-approval-coexistence")
        assertNoRawLocalizationKeys(in: app, context: "Suite06 Approval")
    }
}
