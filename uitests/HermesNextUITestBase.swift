import XCTest

/// Shared helper for HermesNext iPhone 14 Pro Max UI tests (Simplified Chinese).
class HermesNextUITestBase: XCTestCase {
    override func setUp() {
        super.setUp()
        continueAfterFailure = false
    }

    @MainActor
    func launchHermesNext(
        extraArgs: [String] = [],
        appearance: String = "light",
        chineseLocale: Bool = true
    ) -> XCUIApplication {
        let bundle = Bundle(for: HermesNextUITestBase.self)
        func setting(_ key: String, _ fallback: String) -> String {
            (bundle.object(forInfoDictionaryKey: key) as? String).flatMap { $0.isEmpty ? nil : $0 } ?? fallback
        }

        let app = XCUIApplication()
        var args = [
            "-HERMES_BOOTSTRAP_URL", setting("HermesMockGateway", "http://127.0.0.1:18642"),
            "-HERMES_BOOTSTRAP_KEY", "dev-key-0123456789abcdef",
            "-HERMES_BOOTSTRAP_BACKEND", setting("HermesMockBackend", "http://127.0.0.1:19119"),
            "-HERMES_TIPS", "hide",
            "-HERMES_WHATS_NEW", "NO",
            "-push.primeDeclines", "2",
            "-appearance", appearance,
        ]
        if chineseLocale {
            args.append(contentsOf: [
                "-AppleLanguages", "(zh-Hans)",
                "-AppleLocale", "zh_CN",
            ])
        }
        args.append(contentsOf: extraArgs)
        app.launchArguments = args
        app.launch()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30), "HermesNext failed to launch to foreground")
        return app
    }

    @MainActor
    func waitForConnectedRoot(in app: XCUIApplication, timeout: TimeInterval = 25) {
        let sidebarOrChat = app.descendants(matching: .any).matching(
            NSPredicate(format: "identifier IN {'newChatButton', 'sidebarButton', 'composerTextView'} OR label IN {'新对话', 'New Chat', '设置', 'Settings'}")
        ).firstMatch
        _ = sidebarOrChat.waitForExistence(timeout: timeout)
    }

    @MainActor
    func tapFirstMatching(_ app: XCUIApplication, labels: [String], timeout: TimeInterval = 8) -> Bool {
        for label in labels {
            let btn = app.buttons[label].firstMatch
            if btn.waitForExistence(timeout: timeout) && btn.isHittable {
                btn.tap()
                return true
            }
            let anyElem = app.descendants(matching: .any).matching(NSPredicate(format: "label == %@ OR title == %@", label, label)).firstMatch
            if anyElem.waitForExistence(timeout: 1.5) && anyElem.isHittable {
                anyElem.tap()
                return true
            }
        }
        return false
    }

    @MainActor
    func openSettings(in app: XCUIApplication) -> Bool {
        if tapFirstMatching(app, labels: ["设置", "Settings", "gearshape"], timeout: 5) {
            return true
        }
        if tapFirstMatching(app, labels: ["侧边栏", "Sidebar", "sidebar.left"], timeout: 4) {
            return tapFirstMatching(app, labels: ["设置", "Settings"], timeout: 5)
        }
        return false
    }

    @MainActor
    func assertNoRawLocalizationKeys(in app: XCUIApplication, context: String) {
        let suspiciousPattern = try? NSRegularExpression(pattern: #"^[a-z0-9_]+(\.[a-z0-9_]+){2,}$"#)
        let texts = app.staticTexts.allElementsBoundByIndex.prefix(60)
        for elem in texts {
            let label = elem.label.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !label.isEmpty else { continue }
            XCTAssertFalse(label.contains("%@"), "\(context): raw format placeholder leaked in '\(label)'")
            let domainSuffixes = [".com", ".org", ".net", ".io", ".dev", ".app", ".ai", ".cn"]
            if domainSuffixes.contains(where: { label.lowercased().hasSuffix($0) }) || label.contains("://") {
                continue
            }
            if let regex = suspiciousPattern {
                let range = NSRange(label.startIndex..<label.endIndex, in: label)
                XCTAssertNil(regex.firstMatch(in: label, range: range), "\(context): raw localization key leaked in '\(label)'")
            }
        }
    }

    @MainActor
    func attachScreenshot(_ name: String) {
        let shot = XCUIScreen.main.screenshot()
        let attachment = XCTAttachment(screenshot: shot)
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
