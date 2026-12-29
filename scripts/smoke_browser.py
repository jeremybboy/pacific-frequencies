"""Optional local Chromium smoke test. Install Playwright or supply CHROMIUM_PATH."""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from editorial import EDITORS_LETTER_PAGE

ROOT = Path(__file__).resolve().parents[1]
HOME_PAGE = (ROOT / "site/index.html").as_uri()


def check_layout(page, name):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name + " overflow"


def main():
    stories = json.loads((ROOT / "content/stories.json").read_text())
    homepage = json.loads((ROOT / "content/homepage.json").read_text())
    history = next(story for story in stories if story["id"] == homepage["event_history"])
    letter = json.loads((ROOT / "content/editors-letter.json").read_text())
    journey = json.loads((ROOT / "content/listening-journey.json").read_text())
    comparison = journey["comparison"]
    photos = {photo["id"]: photo for photo in json.loads((ROOT / "content/public-photos.json").read_text())}
    entities = {entity["id"]: entity for entity in json.loads((ROOT / "data/entities.json").read_text())}
    sources = {source["id"]: source for source in json.loads((ROOT / "data/sources.json").read_text())}
    expected_entries = len(entities)
    expected_videos = sum(
        item["display"] == "video" for item in json.loads((ROOT / "data/media.json").read_text())
    )
    destinations = {
        "Artists": "artists",
        "Vinyl Shops": "vinyl-shops",
        "Synth Shops": "synth-shops",
        "Collectives": "collectives",
        "Venues": "venues",
        "West Coast DNA": "listen",
    }
    with sync_playwright() as playwright:
        options = {"args": ["--no-sandbox"]}
        if os.environ.get("CHROMIUM_PATH"):
            options["executable_path"] = os.environ["CHROMIUM_PATH"]
        browser = playwright.chromium.launch(**options)
        for name, width, height in (("desktop", 1440, 1000), ("mobile", 390, 844), ("small mobile", 320, 720)):
            page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
            page.route("https://**/*", lambda route: route.abort())
            page.goto(HOME_PAGE)
            check_layout(page, name + " homepage")
            cover = page.locator("#cover img")
            assert cover.count() == 1 and cover.get_attribute("src") == "photos/" + photos[homepage["cover_photo"]]["file"]
            nav = page.get_by_role("navigation", name="Editorial sections")
            assert nav.get_by_role("link").all_text_contents() == ["About", *destinations, "Archive"]
            letter_link = nav.get_by_role("link", name="About")
            box = letter_link.bounding_box()
            assert 0 <= box["y"] and box["y"] + box["height"] <= height
            assert box["y"] < cover.bounding_box()["y"]
            assert page.locator(".masthead").inner_text() == "Pacific Frequencies"
            assert page.locator("#featured > section").first.get_attribute("id") == "artists"
            for photo in page.locator("main img").all():
                photo.scroll_into_view_if_needed()
                assert photo.evaluate("async image => { await image.decode(); return image.naturalWidth > 0; }")
            for label, destination in destinations.items():
                nav.get_by_role("link", name=label, exact=True).click()
                assert page.url.endswith(destination + ".html")
                check_layout(page, name + " " + destination)
                if destination == "venues":
                    page.get_by_role("link", name=history["title"], exact=True).click()
                    assert page.get_by_role("heading", level=1).inner_text() == history["title"]
                    assert page.get_by_role("heading", name="How Desert Hearts started").count() == 1
                    page.get_by_role("navigation", name="Related stories").get_by_role("link", name="MELT before the first record").click()
                    assert page.get_by_role("navigation", name="Related stories").get_by_role("link", name=history["title"]).count() == 1
                elif destination == "listen":
                    assert page.get_by_role("heading", level=1).inner_text() == "West Coast DNA"
                    assert page.get_by_role("table", name=comparison["title"]).count() == 1
                    assert page.locator("#production-notes li").count() == len(journey["production_notes"])
                page.goto(HOME_PAGE)
            for section in ("shops", "events"):
                assert page.locator(f"#{section} .home-card h3").all_text_contents() == [
                    card["title"] for card in homepage[section]
                ]
            roster = page.locator(".home-artist-index")
            assert roster.get_attribute("open") is None
            roster.get_by_text("All artists", exact=True).click()
            assert page.locator("#artists .artist-name:visible").all_text_contents() == [
                artist["name"] for artist in homepage["artists"]
            ]
            artist_links = page.locator("#artists .artist-profile-link")
            expected = [sources[entities[artist["entity"]]["profile"]["source"]]["url"] for artist in homepage["artists"]]
            assert artist_links.evaluate_all("(links) => links.map(link => link.getAttribute('href'))") == expected
            assert page.locator(".entry").count() == 0
            letter_link.click()
            assert page.url.endswith(EDITORS_LETTER_PAGE)
            assert page.get_by_role("heading", level=1).inner_text() == letter["title"]
            check_layout(page, name + " editor’s letter")
            figures = page.locator(".editors-letter .article-prose figure")
            assert figures.count() == 4
            for figure in figures.all():
                assert figure.locator("figcaption").inner_text().strip()
                assert figure.evaluate("(figure) => figure.previousElementSibling.tagName === 'P'")
                photo = figure.locator("img")
                photo.scroll_into_view_if_needed()
                assert photo.evaluate("async image => { await image.decode(); return image.naturalWidth > 0; }")
            page.get_by_text("Records and references", exact=True).click()
            assert page.locator(".letter-footer details[open] a").count() == len(letter["sources"])
            page.get_by_role("link", name="Compare house scenes").click()
            assert page.url.endswith("listen.html#compare-scenes")
            check_layout(page, name + " house comparison")
            table = page.get_by_role("table", name=comparison["title"])
            assert table.get_by_role("rowheader").all_text_contents() == [row["place"] for row in comparison["rows"]]
            assert table.get_by_role("link").count() == sum(len(row["records"]) for row in comparison["rows"])
            assert table.locator("audio, iframe, video").count() == 0
            page.go_back()
            page.get_by_role("link", name="Continue with the LA listening guide").click()
            assert page.url.endswith("story-los-angeles-on-record.html")
            page.goto(HOME_PAGE)
            page.get_by_role("link", name="Hear the three records").click()
            assert page.url.endswith("story-los-angeles-on-record.html#start-listening")
            listening = page.locator("#start-listening")
            assert listening.get_by_role("listitem").count() == 3
            assert listening.get_by_role("link").count() == 3
            for story in stories:
                check_layout(page, name + " " + story["title"])
                assert page.get_by_role("heading", level=1).inner_text() == story["title"]
                for paragraph in story["body"]:
                    if photo_id := paragraph.get("photo"):
                        filename = photos[photo_id]["file"]
                        photo = page.locator(f'.article-prose figure img[src="photos/{filename}"]')
                        photo.scroll_into_view_if_needed()
                        assert photo.evaluate("async image => { await image.decode(); return image.naturalWidth > 0; }")
                next_story = page.locator(".next-story a")
                if next_story.count():
                    next_story.click()
            page.goto(HOME_PAGE)
            page.locator("#shops h3").get_by_role("link", name=homepage["shops"][0]["title"]).click()
            assert page.url.endswith("story-at-the-agora-bins.html")
            photo_tag = page.locator(".article-photographs .photo-tags").get_by_role("link", name="Agora Records")
            photo_tag.first.click()
            assert page.url.endswith("vinyl-shops.html#agora")
            page.get_by_role("navigation", name="Editorial sections").get_by_role("link", name="Archive").click()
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
            archive_nav = page.get_by_role("navigation", name="Archive collections")
            archive_nav.get_by_role("link", name="Listening guides").click()
            check_layout(page, name + " listening room")
            assert page.locator(".track-row").count() == 9
            record_photo = page.locator("#featured-record img")
            record_photo.scroll_into_view_if_needed()
            assert record_photo.evaluate("async image => { await image.decode(); return image.naturalWidth > 0; }")
            assert page.locator("#watch .media-item a[href^='https://www.youtube.com/']").count() == expected_videos
            assert page.locator("iframe, audio, video").count() == 0
            page.get_by_role("navigation", name="Editorial sections").get_by_role("link", name="Archive").click()
            page.get_by_role("navigation", name="Archive collections").get_by_role("link", name="Photo archive").click()
            check_layout(page, name + " photo archive")
            gallery = page.locator(".photograph-grid img")
            assert gallery.count() == len(photos)
            assert page.locator('[data-photo-reference="yoon-after-dark"]').count() == 1
            gallery.first.scroll_into_view_if_needed()
            assert gallery.first.evaluate("async image => { await image.decode(); return image.naturalWidth > 0; }")
            subject = page.get_by_role("navigation", name="Photo subjects")
            subject.get_by_text("Parties and spaces").click()
            assert page.url.endswith("photos.html#photos-scenes")
            page.goto(HOME_PAGE)
            page.locator("#artists .artist-features").get_by_role("link", name="Adam Rose", exact=True).click()
            assert page.url.endswith("artists.html#adam-rose")
            adam = page.locator("#adam-rose")
            assert adam.locator(".context-links").get_by_role("link", name="Interview: Adam Rose").count() == 1
            assert adam.locator(".context-links").get_by_role("link", name="Glendale Dub (DS004)").count() == 1
            page.goto(HOME_PAGE)
            page.locator("#artists .artist-features").get_by_role("link", name="Lubelski", exact=True).click()
            assert page.url.endswith("artists.html#lubelski")
            assert page.locator("#lubelski .context-links").get_by_role("link", name="Artist.log: Lubelski").count() == 1
            page.goto(HOME_PAGE)
            page.locator("#shops").get_by_role("link", name="Luke", exact=True).click()
            assert page.url.endswith("artists.html#luke")
            luke = page.locator("#luke")
            assert luke.get_by_role("link", name="Luke on Resident Advisor").count() == 1
            assert luke.get_by_role("heading", name="Harold’s notes").count() == 1
            assert luke.locator(".context-links").get_by_role("link", name="Tanz Talks 009: Agora").count() == 1
            luke.locator(".entry-related").get_by_role("link", name="Agora Records").click()
            assert page.url.endswith("vinyl-shops.html#agora")
            page.close()

        page = browser.new_page(java_script_enabled=False, viewport={"width": 800, "height": 900})
        page.route("https://**/*", lambda route: route.abort())
        page.goto(HOME_PAGE)
        page.get_by_role("navigation", name="Editorial sections").get_by_role("link", name="About").click()
        assert page.get_by_role("heading", level=1).inner_text() == letter["title"]
        page.locator(".masthead").get_by_role("link", name="Pacific Frequencies").click()
        page.locator("#shops h3").get_by_role("link", name=homepage["shops"][0]["title"]).click()
        assert page.get_by_role("heading", level=1).inner_text() == stories[1]["title"]
        page.get_by_role("navigation", name="Editorial sections").get_by_text("Archive", exact=True).click()
        assert page.locator(".entry").count() == expected_entries and page.locator("#filters").is_hidden()
        browser.close()
    print("Browser smoke tests passed; publisher playback was outside these checks.")


if __name__ == "__main__":
    main()
