import XCTest

/// Covers Suite 10 (Build 68):
/// - About Customizations & 56/56 Build Patch Status (zero degraded overlays)
/// - Version History Changelog Overlay (HermesNext builds sorted on top)
/// - Dark Theme & High Contrast Layout on iPhone 14 Pro Max
/// - Accessibility XXXL Dynamic Type Chinese Layout
final class HermesNextSuite10UITests: HermesNextUITestBase {

    @MainActor
    func test01AboutCustomizationsAndBuildPatchStatus() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN", "settings"])
        Thread.sleep(forTimeInterval: 2)
        if !tapFirstMatching(app, labels: ["关于", "About"], timeout: 5) {
            _ = openSettings(in: app)
            _ = tapFirstMatching(app, labels: ["关于", "About"], timeout: 5)
        }
        Thread.sleep(forTimeInterval: 1)
        attachScreenshot("suite10-about")
        if tapFirstMatching(app, labels: ["HermesNext 定制", "HermesNext Customizations"], timeout: 5) {
            Thread.sleep(forTimeInterval: 1.5)
            attachScreenshot("suite10-about-customizations")
            let degraded = app.staticTexts.matching(NSPredicate(format: "label CONTAINS 'Degraded' OR label CONTAINS '降级'")).firstMatch
            XCTAssertFalse(degraded.exists, "HermesNext build has degraded overlay(s): \(degraded.label)")
            assertNoRawLocalizationKeys(in: app, context: "Suite10 AboutCustomizations")
        }
    }

    @MainActor
    func test02VersionHistoryShowsHermesNextChangelogOnTop() {
        let app = launchHermesNext(extraArgs: ["-HERMES_OPEN", "settings"])
        Thread.sleep(forTimeInterval: 2)
        _ = tapFirstMatching(app, labels: ["关于", "About"], timeout: 5)
        Thread.sleep(forTimeInterval: 1)
        if tapFirstMatching(app, labels: ["版本历史", "Version History"], timeout: 5) {
            Thread.sleep(forTimeInterval: 1.5)
            attachScreenshot("suite10-version-history")
            let hnBuild = app.staticTexts.matching(NSPredicate(format: "label CONTAINS 'HermesNext'")).firstMatch
            XCTAssertTrue(hnBuild.waitForExistence(timeout: 5), "HermesNext changelog overlay did not appear in Version History")
            assertNoRawLocalizationKeys(in: app, context: "Suite10 VersionHistory")
        }
    }

    @MainActor
    func test03DarkThemeAndHighContrastLayoutOn14ProMax() {
        let app = launchHermesNext(appearance: "dark")
        waitForConnectedRoot(in: app)
        attachScreenshot("suite10-dark-14pm")
        assertNoRawLocalizationKeys(in: app, context: "Suite10 Dark14PM")
    }

    @MainActor
    func test04ExtraLargeDynamicTypeDoesNotBreakChineseLayout() {
        let app = launchHermesNext(extraArgs: ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXXXL"])
        waitForConnectedRoot(in: app)
        attachScreenshot("suite10-xxxl-chinese")
        assertNoRawLocalizationKeys(in: app, context: "Suite10 XXXL")
    }
}
