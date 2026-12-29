"""Optional local Chromium smoke test. Install Playwright or supply CHROMIUM_PATH."""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HOME_PAGE = (ROOT / "site/index.html").as_uri()


def check_layout(page, name):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name + " overflow"


def main():
    expected_entries = len(json.loads((ROOT / "data/entities.json").read_text()))
    expected_photos = len(json.loads((ROOT / "content/public-photos.json").read_text()))
    expected_videos = sum(
        item["display"] == "video" for item in json.loads((ROOT / "data/media.json").read_text())
    )
    with sync_playwright() as playwright:
        options = {"args": ["--no-sandbox"]}
        if os.environ.get("CHROMIUM_PATH"):
            options["executable_path"] = os.environ["CHROMIUM_PATH"]
        browser = playwright.chromium.launch(**options)
        for name, width, height in (("desktop", 1440, 1000), ("mobile", 390, 844)):
            page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
            page.route("https://**/*", lambda route: route.abort())
            page.goto(HOME_PAGE)
            check_layout(page, name + " homepage")
            assert page.locator(".feature-teaser").count() == 2
            assert page.locator(".entry").count() == 0
            page.get_by_role("link", name="At the Agora bins").click()
            assert page.url.endswith("story-at-the-agora-bins.html")
            photo_tag = page.locator(".article-photographs .photo-tags").get_by_role("link", name="Agora Records")
            photo_tag.first.click()
            assert page.url.endswith("archive.html#agora")
            assert page.locator(".entry:visible").count() == expected_entries
            check_layout(page, name + " archive")
            if name == "desktop":
                page.locator("#q").fill("Future Sound")
                assert page.locator(".entry:visible").count() == 1
                assert page.locator(".entry:visible h3").inner_text() == "Future Music"
                page.locator("#reset").click()
                assert page.locator(".entry:visible").count() == expected_entries
                page.locator("#filter-section").select_option("scenes")
                assert 5 < page.locator(".entry:visible").count() < expected_entries
            navigation = page.get_by_role("navigation", name="Editorial sections")
            navigation.get_by_text("Listen", exact=True).click()
            check_layout(page, name + " listening room")
            assert page.locator(".track-row").count() == 9
            assert page.locator("#featured-record img").evaluate("(image) => image.complete && image.naturalWidth > 0")
            assert page.locator("#watch .media-item a[href^='https://www.youtube.com/']").count() == expected_videos
            assert page.locator("iframe, audio, video").count() == 0
            navigation.get_by_text("Reading Room", exact=True).click()
            assert page.locator(".reading-item").count() == 69
            navigation.get_by_text("Photos", exact=True).click()
            check_layout(page, name + " photo archive")
            gallery = page.locator(".photograph-grid img")
            assert gallery.count() == expected_photos
            assert gallery.first.evaluate("async image => { await image.decode(); return image.naturalWidth > 0; }")
            subject = page.get_by_role("navigation", name="Photo subjects")
            subject.get_by_text("Parties and spaces").click()
            assert page.url.endswith("photos.html#photos-scenes")
            page.close()

        page = browser.new_page(java_script_enabled=False, viewport={"width": 800, "height": 900})
        page.route("https://**/*", lambda route: route.abort())
        page.goto(HOME_PAGE)
        page.get_by_role("link", name="At the Agora bins").click()
        assert page.get_by_role("heading", level=1).inner_text() == "At the Agora bins"
        page.get_by_role("navigation", name="Editorial sections").get_by_text("Archive", exact=True).click()
        assert page.locator(".entry").count() == expected_entries and page.locator("#filters").is_hidden()
        browser.close()
    print("Browser smoke tests passed; publisher playback was outside these checks.")


if __name__ == "__main__":
    main()
