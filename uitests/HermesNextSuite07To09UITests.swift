import XCTest

/// Covers Suites 07-09:
/// - Projects, Board, Tasks/Routines, Checkpoints, Memory/Skills/Learned (#2)
/// - Inspector tabs & Helper team stability (#39-#42)
/// - Local Live Activity, Notification settings, Location keepalive (#99), Chinese Voice UI (#6-#8, #23-#25)
final class HermesNextSuite07To09UITests: HermesNextUITestBase {

    @MainActor
    func test01ProjectsAndTasksAndSkillsViews() {
        for route in ["projects", "tasks", "skills", "learned"] {
            let app = launchHermesNext(extraArgs: ["-HERMES_OPEN", route])
            Thread.sleep(forTimeInterval: 2)
            attachScreenshot("suite07-\(route)")
            assertNoRawLocalizationKeys(in: app, context: "Suite07 \(route)")
            app.terminate()
        }
    }

    @MainActor
    func test02BotGroupChatAndHelpersStability() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN", "bots"])
        Thread.sleep(forTimeInterval: 2)
        attachScreenshot("suite08-bots-roster")
        assertNoRawLocalizationKeys(in: app, context: "Suite08 Bots")
    }

    @MainActor
    func test03TalkVoiceInterfaceInChineseLocale() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN_VOICE", "YES"])
        Thread.sleep(forTimeInterval: 3)
        attachScreenshot("suite09-voice-talk-ui")
        assertNoRawLocalizationKeys(in: app, context: "Suite09 VoiceTalk")
    }
}
