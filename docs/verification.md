# Local verification

- Canonical data validation: passed (51 entities, 43 source records, 36 relationships, 20 media records, 6 sections, 180 intake records).
- Six Python unit tests: passed, including negative controls for missing sources, invalid relationship targets, unlicensed images, duplicate IDs and generated page navigation.
- Chromium browser smoke tests using the generated HTML loaded with `set_content`: passed at 1440 and 390 CSS pixels, no horizontal overflow; search by tentative alias (Future Sound) found Future Music; section filtering and reset worked; clicking a video created the player iframe; content remained accessible with JavaScript disabled.
- Desktop and mobile render visually reviewed with external requests blocked. The licensed-photo fallback is visible; online image rendering and playback were not verified. The README SVG was rendered and visually inspected.
- Container network diagnostics: external DNS failed; link-check success not claimed. Browser file-URL navigation was blocked by the local administrator policy, so the HTML was tested directly as content instead.
- Remote GitHub: authenticated account inspected; `pacific-frequencies` lookup returned 404 (not found or not accessible). No create-repository connector action was exposed, and publication visibility has not been confirmed. No push, PR, ruleset, CI run or Pages deployment claimed.

The prototype passes local structural and browser interaction gates; publication is contingent on editorial review, visibility approval and live media/rights checks.

## Local photo edition verification

- All 85 supplied stills were decoded for editorial selection; 26 selected derivatives passed manifest integrity and dimension checks. No source image was altered. The 25 videos are not included.
- All nine unit tests passed, including public-build privacy and private-preview validation. Existing browser smoke tests passed.
- Chromium rendered the private photo edition via injected standalone HTML at 1440 × 1050 and 390 × 844; all 26 embedded images decoded and no horizontal overflow was detected. Homepage, Scenes, Sound Lab and Field Notes were visually inspected. File navigation was blocked by the managed browser, so the page was rendered from its actual HTML content instead.
- Derivatives contain no EXIF, XMP or ICC metadata; original filenames and source hashes are confined to the ignored private manifest. External media availability remains untested.

## Codex handoff verification (latest)

- Current archive validation passed: 65 entities, 85 source records, 45 relationships, 20 public media records, six sections, 180 research leads and 69 annotated Reading Room entries. Ten unit tests passed, including a new invalid-source negative control and private preview isolation.
- Final public Chromium smoke tests passed at desktop/mobile widths, including search/filter/reset, click-to-load video iframe creation and no-JS content availability. New source texts were retrieved from publisher pages or indexed results, not live playback tests.
- Private desktop/mobile checks passed on the expanded Reading Room edition (52 decoded embedded images, 69 link entries, exact Adam Rose URL, no overflow). After moving the Reading Room below the six sections, the final public build/test suite and desktop private repeat passed; the repeated private mobile screenshot run timed out. No claim of a hosted mobile/browser acceptance test.
- The updated overview SVG was rendered and visually inspected. Reading Room desktop and mobile layout was reviewed. All 52 original SHA-256 mappings were checked against the exact original upload and eight separately supplied references; derivatives passed integrity validation. No public publication rights were inferred.
- External live playback, remote media loading, and deployment remain unverified. The handoff intentionally requires actual Codex authentication, owner visibility and rights approval, and human merge. No repo or Pages URL has been created or verified.

## GitHub import verification

- The supplied public HTML rebuilt byte for byte before import changes. The current archive validates with all 65 entities, 85 sources, 45 relationships, 20 media records, 69 Reading Room entries, and 180 research leads. One personal playlist URL stays in the local handoff.
- Chrome checks at 1440 and 390 CSS pixels covered editorial navigation, the Reading Room, search, filters, JavaScript-off reading, and visual layout. Both Wikimedia cover photographs loaded. All 52 supplied images decoded in the local photo edition. Their filenames, hashes and image data were absent from the public HTML.
- An HTTP HEAD check returned 200 for 67 of 76 Reading Room and media URLs, including the Adam Rose interview and all five publisher video pages. Nine URLs returned access or connection errors with HEAD, and several were independently retrievable by browser or search index. URL checks do not establish playback.
- The original handoff generated five expected YouTube player URLs with network requests blocked. The public edition links directly to the publishers. The Pages workflow packages only the generated HTML and public source index, with deployment gated on a push to protected `main`.
- The typography pass loaded the bundled Instrument Sans font in both editions at 320, 390, 768 and 1440 CSS pixels. Chrome verified keyboard entry, navigation, photo decoding and horizontal fit at each width.

## Magazine edition

- Chrome verified both editions at 320, 390, 768 and 1440 CSS pixels. All visible and lazy-loaded photographs decoded, and the cover, feature and article photographs kept their natural proportions. The local build rendered all 52 supplied references once.
- The cover link, contents, citation targets, related stories, archive search and Reading Room worked locally. Public articles opened with JavaScript disabled. The article media lists use publisher links, with playback outside this review.
- Fourteen of the 18 article reference URLs returned HTTP 200 to a HEAD request. The four that rejected that request were found through the publisher page or search index.

## Documentary photo and navigation draft

- A clean staging build matched the local site directory byte for byte. Five metadata-stripped WebPs are the only approved-candidate photos in the public artifact. No original media or private preview files are present in it.
- Chrome verified the homepage, photographed Maestropolis release, archive tags, search, Reading Room, story pages and old article links at 320, 390, 768 and 1440 CSS pixels in both editions. Article navigation works without JavaScript.
- The Maestropolis label page identifies the pictured vinyl release and provides its playback and official artwork. Playback was outside the automated checks.

## Photo archive

- The archive displays 47 unique source stills, 50.5% of the 93 supplied still-image files. All rendered photos have captions and alternate text. The build includes only allowlisted WebP assets with embedded metadata removed.

## LA house story draft

- Public and private builds passed validation, with 11 passing unit tests. The photo index includes 47 original stills and one supplied YOON reference. The private preview still embeds all 52 private manifest entries exactly once.
- Local Chromium at 1440 and 390 CSS pixels followed the listening link and the full article sequence, decoded the inline photographs and checked archive, listening and photo navigation. The cover and selected stories also fit at 320 CSS pixels. The article and archive navigation worked with JavaScript disabled.
- Publisher links are available from the stories and Listening Room. Publisher playback was outside the browser check.
