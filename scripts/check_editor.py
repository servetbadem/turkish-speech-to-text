"""Optional browser regression test. Requires a running local server and Chrome."""

import json

from playwright.sync_api import sync_playwright


def main():
    sample = {
        "duration": 6,
        "elapsed": 1,
        "segments": [
            {
                "start": 0,
                "end": 3,
                "text": "İzmir çok güzel",
                "words": [{"word": "İzmir", "probability": 0.3}],
            },
            {"start": 3, "end": 6, "text": "Merhaba İzmir"},
        ],
    }
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.set_default_timeout(6000)
        page.goto("http://127.0.0.1:8000")
        page.set_input_files(
            "#project",
            {
                "name": "example.json",
                "mimeType": "application/json",
                "buffer": json.dumps(sample).encode(),
            },
        )
        page.wait_for_selector("textarea")
        page.click("#review")
        assert page.locator("textarea:visible").count() == 1
        page.click("#review")
        page.fill("#search", "izmir")
        page.once("dialog", lambda dialog: dialog.accept("Ankara"))
        page.click("#replace")
        assert page.locator("textarea").last.input_value() == "Merhaba Ankara"
        page.click("#undo")
        assert page.locator("textarea").last.input_value() == "Merhaba İzmir"
        page.select_option("#format", label="JSON")
        with page.expect_download() as download:
            page.click("#save")
        saved = json.loads(download.value.path().read_text(encoding="utf8"))
        assert saved["segments"] == sample["segments"]
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate("document.documentElement.scrollWidth<=375")
        browser.close()


if __name__ == "__main__":
    main()
