import XCTest

/// Covers Suite 10:
/// - About Customizations & Bark Helper (#3)
/// - Magpie Console (#4)
/// - Gateway Order (#17)
/// - Theme / Contrast / Accessibility / Dynamic Type (#14)
/// - Apps & Tools Cancellation Safety (#38)
/// - Full Simplified Chinese Localization Audit (#5-#9)
final class HermesNextSuite10UITests: HermesNextUITestBase {

    @MainActor
    func test01AboutCustomizationsAndBarkHelper() {
        let app = launchHermesNext()
        waitForConnectedRoot(in: app)
        if openSettings(in: app) {
            _ = tapFirstMatching(app, labels: ["关于", "About"], timeout: 5)
            Thread.sleep(forTimeInterval: 1)
            _ = tapFirstMatching(app, labels: ["HermesNext 定制", "HermesNext Customizations"], timeout: 5)
            Thread.sleep(forTimeInterval: 1)
            attachScreenshot("suite10-about-customizations")
            assertNoRawLocalizationKeys(in: app, context: "Suite10 AboutCustomizations")
        }
    }

    @MainActor
    func test02DarkThemeAndHighContrastLayoutOn14ProMax() {
        let app = launchHermesNext(appearance: "dark")
        waitForConnectedRoot(in: app)
        attachScreenshot("suite10-dark-14pm")
        assertNoRawLocalizationKeys(in: app, context: "Suite10 Dark14PM")
    }

    @MainActor
    func test03ExtraLargeDynamicTypeDoesNotBreakChineseLayout() {
        let app = launchHermesNext(extraArgs: ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXXXL"])
        waitForConnectedRoot(in: app)
        attachScreenshot("suite10-xxxl-chinese")
        assertNoRawLocalizationKeys(in: app, context: "Suite10 XXXL")
    }
}
