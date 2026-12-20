import XCTest

/// Covers Suites 07-09 (Build 68):
/// - Projects, Tasks/Routines, Skills, Learned routes
/// - Bots Roster & Group Chat stability
/// - Multi-Profile Plugin Survey UI resilience (#139/#143)
/// - Chinese Voice Talk UI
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
        app.terminate()

        let groupApp = launchHermesNext(extraArgs: ["-HERMES_OPEN", "group:launch-crew"])
        Thread.sleep(forTimeInterval: 2.5)
        attachScreenshot("suite08-group-chat")
        assertNoRawLocalizationKeys(in: groupApp, context: "Suite08 GroupChat")
    }

    @MainActor
    func test03PluginsMultiProfileSurveyPage() {
        let app = launchHermesNext(extraArgs: [
            "-HERMES_PLUGINS_ASKED", "YES",
            "-HERMES_PASTEBOARD", "none",
            "-HERMES_OPEN", "settings",
            "-HERMES_APPS_TOOLS", "plugins:profiles:hermes-app-push",
        ])
        Thread.sleep(forTimeInterval: 3.5)
        attachScreenshot("suite08-plugins-multi-profile")
        assertNoRawLocalizationKeys(in: app, context: "Suite08 PluginsSurvey")
    }

    @MainActor
    func test04TalkVoiceInterfaceInChineseLocale() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN_VOICE", "YES"])
        Thread.sleep(forTimeInterval: 3)
        attachScreenshot("suite09-voice-talk-ui")
        assertNoRawLocalizationKeys(in: app, context: "Suite09 VoiceTalk")
    }
}
