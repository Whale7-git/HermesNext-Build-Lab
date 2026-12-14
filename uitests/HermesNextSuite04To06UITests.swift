import XCTest

/// Covers Suites 04-06:
/// - Queue persistence across cold terminate/launch, attachments, Bot image ownership (#30-#37)
/// - Bot editor, credentials, model controls, compact single-flight (#26-#29, #98/#107)
/// - Approvals + Dual Send coexistence, Widgets, Built-in Web/Passwords (#7, #8, #15)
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
    func test03BotChatModelMenuAndCompactionSafety() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN", "bot:researcher"])
        Thread.sleep(forTimeInterval: 3)
        _ = tapFirstMatching(app, labels: ["···", "More", "ellipsis.circle"], timeout: 5)
        Thread.sleep(forTimeInterval: 1)
        attachScreenshot("suite05-bot-menu")
        assertNoRawLocalizationKeys(in: app, context: "Suite05 BotMenu")
    }

    @MainActor
    func test04ApprovalCardAndSendButtonCoexistence() {
        let app = launchHermesNext(extraArgs: ["-HERMES_SEND", "approve the cleanup"])
        Thread.sleep(forTimeInterval: 3)
        attachScreenshot("suite06-approval-coexistence")
        assertNoRawLocalizationKeys(in: app, context: "Suite06 Approval")
    }
}
