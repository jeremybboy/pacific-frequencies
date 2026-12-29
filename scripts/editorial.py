"""Render cover, story pages and photograph links from the editorial archive."""
from html import escape
import json
import re

from field_photos import render_photo


EDITORS_LETTER_PAGE = "editors-letter.html"
COLLECTION_GROUPS = {
    "vinyl-shops": {"Record shops": ("record shop",)},
    "synth-shops": {"Instrument shops": ("instrument shop",)},
    "collectives": {"Organizers and sound systems": ("collective",)},
    "venues": {
        "Parties and venues": ("event", "venue"),
        "Festivals": ("festival",),
    },
    "artists": {"Profiles": ("artist",)},
}
COLLECTION_FOR_TYPE = {
    kind: page
    for page, groups in COLLECTION_GROUPS.items()
    for kinds in groups.values()
    for kind in kinds
}


def subject_url(entry):
    page = COLLECTION_FOR_TYPE.get(entry["type"], "archive")
    return f'{page}.html#{entry["id"]}'


def place_local_photos(photos, stories, private_dir):
    if not photos:
        return {}, []
    first = stories[0]["id"]
    cover, lead_story = [photo["id"] for photo in photos if photo["section"] == "hero"]
    assignments = {("cover", first): [cover], ("articles", first): [lead_story]}
    config_path = private_dir / "editorial-photos.json"
    if config_path.is_file():
        config = json.loads(config_path.read_text())
        assignments[("cover", first)] = [config.get("cover", cover)]
        for placement in ("features", "articles"):
            for story_id, selection in config.get(placement, {}).items():
                assignments[(placement, story_id)] = [selection] if isinstance(selection, str) else selection

    by_id = {photo["id"]: photo for photo in photos}
    allowed = {("cover", first)}
    allowed.update(("features", story["id"]) for story in stories[1:] if story.get("featured", True))
    allowed.update(("articles", story["id"]) for story in stories)
    selected = [photo_id for group in assignments.values() for photo_id in group]
    if not set(assignments) <= allowed or not set(selected) <= by_id.keys() or len(selected) != len(set(selected)):
        raise ValueError("Local placements must use distinct photographs and valid story roles")
    placed = {key: [by_id[photo_id] for photo_id in group] for key, group in assignments.items()}
    return placed, [photo for photo in photos if photo["id"] not in selected]


def story_url(story):
    return "story-" + story["id"] + ".html"


def article_photos(story, local_photos, image):
    photos = local_photos.get(("articles", story["id"]))
    if photos:
        return "".join(render_photo(photo, editorial=True) for photo in photos)
    primary = [story["image"]] if story.get("image") else []
    return "".join(image(photo_id, documentary=True) for photo_id in story.get("article_images", primary))


def render_artist_profile(entry, sources):
    profile = entry.get("profile")
    if not profile:
        return ""
    url = escape(sources[profile["source"]]["url"], quote=True)
    label = escape(profile["platform"])
    description = escape(f'{entry["name"]} on {profile["platform"]}', quote=True)
    return f'<a class="artist-profile-link" href="{url}" aria-label="{description}">{label} ↗</a>'


def render_artist_list(artists, entities, sources):
    rows = []
    for artist in artists:
        entry = entities[artist["entity"]]
        name = escape(artist["name"])
        profile = render_artist_profile(entry, sources)
        rows.append(f'<li><a class="artist-name" href="{subject_url(entry)}">{name}</a>{profile}</li>')
    return f'<ul class="artist-index" role="list">{"".join(rows)}</ul>'


def render_artist_features(features, entities):
    rows = []
    for feature in features:
        entry = entities[feature["entity"]]
        rows.append(f'<li><a href="{subject_url(entry)}">{escape(entry["name"])}</a>'
                    f'<p>{escape(feature["note"])}</p></li>')
    return f'<ul class="artist-features" role="list">{"".join(rows)}</ul>'


def render_history_feature(story, image=None):
    photograph = image(story["image"], documentary=True, eager=True) if image else ""
    css_class = "history-feature history-with-photo" if photograph else "history-feature"
    heading = "h2" if photograph else "h3"
    return f"""
      <article class="{css_class}">
        <div>
          <p class="story-label">{escape(story["kind"])}</p>
          <{heading}><a href="{story_url(story)}">{escape(story["title"])}</a></{heading}>
          <p>{escape(story["intro"])}</p>
        </div>{photograph}
      </article>"""


def render_front(homepage, stories, entities, sources, local_photos, image):
    cover = stories[0]
    by_id = {story["id"]: story for story in stories}
    cover_override = local_photos.get(("cover", cover["id"]))
    cover_image = (
        render_photo(cover_override[0], editorial=True) if cover_override
        else image(homepage["cover_photo"], documentary=True, eager=True)
    )
    listening_link = (
        f'<a class="story-action" href="{story_url(cover)}#start-listening">Hear the three records ↗</a>'
        if cover.get("listening") else ""
    )

    def render_card(card):
        story_id = card.get("story")
        local = local_photos.get(("features", story_id))
        photograph = (
            "".join(render_photo(photo, editorial=True) for photo in local) if local
            else image(card["photo"], documentary=True)
        )
        target = story_url(by_id[story_id]) if story_id else subject_url(entities[card["entity"]])
        links = []
        for key in card.get("related", []):
            name = entities[key]["name"]
            label = f'{card["category"]} profile' if card["title"] == name else name
            links.append(f'<a href="{subject_url(entities[key])}">{escape(label)}</a>')
        related = f'<p class="home-related">{" · ".join(links)}</p>' if links else ""
        return f"""
        <article class="home-card">
          {photograph}
          <div class="teaser-copy">
            <p class="story-label">{escape(card["category"])}</p>
            <h3><a href="{target}">{escape(card["title"])}</a></h3>
            <p>{escape(card["text"])}</p>{related}
          </div>
        </article>"""

    vinyl_shops = "".join(render_card(card) for card in homepage["shops"] if card["category"] == "Vinyl shop")
    synth_shops = "".join(render_card(card) for card in homepage["shops"] if card["category"] == "Instrument shop")
    collectives = "".join(render_card(card) for card in homepage["events"] if card["category"] == "Organizer")
    venues = "".join(render_card(card) for card in homepage["events"] if card["category"] in {"Venue", "Festival"})
    atmosphere = "".join(image(photo_id, documentary=True) for photo_id in homepage["atmosphere"])
    history = render_history_feature(by_id[homepage["event_history"]])
    artist_features = render_artist_features(homepage["featured_artists"], entities)
    artists = render_artist_list(homepage["artists"], entities, sources)

    return f"""
    <section class="cover-story" id="cover">
      {cover_image}
      <div class="cover-copy">
        <h2><a href="{story_url(cover)}">{escape(cover["title"])}</a></h2>
        <p>{escape(cover["intro"])}</p>
        {listening_link}
      </div>
    </section>
    <div id="featured">
      <section class="home-section" id="artists">
        <h2><a href="artists.html">Artists</a></h2>
        {artist_features}
        <details class="home-artist-index"><summary>All artists</summary>{artists}</details>
      </section>
      <div class="home-shop-grid" id="shops">
        <section class="home-section" id="vinyl-shops">
          <h2><a href="vinyl-shops.html">Vinyl Shops</a></h2>{vinyl_shops}
        </section>
        <section class="home-section" id="synth-shops">
          <h2><a href="synth-shops.html">Synth Shops</a></h2>{synth_shops}
        </section>
      </div>
      <div class="home-section" id="events">
        <div class="home-event-grid">
          <section id="collectives">
            <h2><a href="collectives.html">Collectives</a></h2>{collectives}
          </section>
          <section id="venues">
            <h2><a href="venues.html">Venues</a></h2>{history}
            <div class="home-grid home-grid-venues">{venues}</div>
          </section>
        </div>
        <div class="home-atmosphere">
          <h3>Daylight to red light</h3>
          <div class="home-grid">{atmosphere}</div>
        </div>
      </div>
      <section class="home-section" id="west-coast-dna">
        <h2><a href="listen.html">West Coast DNA</a></h2>
        <p>Compare West Coast house with French Touch, German dub techno and other scenes.</p>
        <a class="story-action" href="listen.html#compare-scenes">Compare house scenes ↗</a>
      </section>
    </div>"""


def render_contents(sections, entities, stories):
    items = []
    additional = [story for story in stories if not story.get("featured", True)]
    for section in sections:
        section_id = section["id"]
        title = escape(section["title"])
        entry = entities.get(section.get("featured_entity"))
        pick = f'<a href="#{entry["id"]}">{escape(entry["name"])}</a>' if entry else escape(section.get("index_text", ""))
        story_links = [f'<a href="{story_url(story)}">{escape(story["title"])}</a>'
                       for story in additional if story["section"] == section_id]
        pick = " · ".join(item for item in [pick, *story_links] if item)
        detail = f"<p>{pick}</p>" if pick else ""
        items.append(f'<li><h3><a href="#{section_id}">{title}</a></h3>{detail}</li>')
    return f"""
    <section class="issue-contents" aria-labelledby="issue-contents">
      <h1 id="issue-contents">Explore the archive</h1>
      <nav class="archive-destinations" aria-label="Archive collections">
        <a href="photos.html">Photo archive</a>
        <a href="listen.html">Listening guides</a>
        <a href="#archive">Source directory</a>
      </nav>
      <ul>{"".join(items)}</ul>
    </section>"""


def render_article(story, next_story, sections, entities, sources, photographs, home_url, image, stories):
    story_id = "story-" + story["id"]
    reference_ids = list(dict.fromkeys(source_id for paragraph in story["body"]
                                       for source_id in paragraph["sources"]))
    numbers = {source_id: number for number, source_id in enumerate(reference_ids, 1)}
    evidence = []
    for paragraph in story["body"]:
        if heading := paragraph.get("heading"):
            evidence.append(f'<h2>{escape(heading)}</h2>')
        citations = []
        for source_id in paragraph["sources"]:
            number = numbers[source_id]
            source_title = escape(sources[source_id]["title"], quote=True)
            citations.append(
                f'<a href="#{story_id}-source-{number}" aria-label="Source {number}: {source_title}">{number}</a>'
            )
        evidence.append(f'<p>{escape(paragraph["text"])} <sup>{", ".join(citations)}</sup></p>')
        if photo := paragraph.get("photo"):
            evidence.append(image(photo, documentary=True))
    source_links = "".join(
        f'<li id="{story_id}-source-{number}">{publisher_link(sources[source_id])}</li>'
        for number, source_id in enumerate(reference_ids, 1)
    )
    media_links = "".join(
        f'<li><span class="story-label">{escape(item["kind"])}</span> {publisher_link(sources[item["source"]])}</li>'
        for item in story["links"]
    )
    related_links = "".join(
        f'<li><a href="{subject_url(entities[record])}">{escape(entities[record]["name"])}</a></li>'
        for record in story["related"]
    )
    more_stories = "".join(
        f'<li><a href="{story_url(stories[key])}">{escape(stories[key]["title"])}</a></li>'
        for key in story.get("related_stories", [])
    )
    continue_reading = f'<nav class="related-stories" aria-label="Related stories"><h2>Related stories</h2><ul>{more_stories}</ul></nav>' if more_stories else ""
    next_link = (
        f'<p class="next-story"><span class="story-label">Next story</span> '
        f'<a href="{story_url(next_story)}">{escape(next_story["title"])}</a></p>' if next_story else ""
    )
    photo_section = f'<div class="article-photographs">{photographs}</div>' if photographs else ""
    listen_section = ""
    if picks := story.get("listening"):
        tracks = "".join(
            f'<li><div><p class="story-label">{escape(pick["artist"])}</p>'
            f'{publisher_link(sources[pick["source"]])}</div><p>{escape(pick["cue"])}</p></li>'
            for pick in picks
        )
        listen_section = f"""
      <section class="story-listen" id="start-listening">
        <h2>Start with three records</h2>
        <ol>{tracks}</ol>
      </section>"""
    byline = f' · {escape(story["byline"])}' if story.get("byline") else ""
    return f"""
    <article class="editorial-article" id="{story_id}">
      <header class="article-head">
        <a href="{escape(home_url, quote=True)}#featured" class="article-return">← In this edition</a>
        <p class="story-label">{escape(sections[story["section"]])} · {escape(story["kind"])}{byline}</p>
        <h1>{escape(story["title"])}</h1>
        <p class="article-deck">{escape(story["intro"])}</p>{continue_reading}
      </header>{listen_section}{photo_section}
      <div class="article-layout">
        <div class="article-prose">{"".join(evidence)}{next_link}</div>
        <aside class="article-aside" aria-label="Sources and related material">
          <h2>Read, listen and watch</h2>
          <ul>{media_links}</ul>
          <h2>People and places</h2>
          <ul>{related_links}</ul>
        </aside>
      </div>
      <div class="article-sources">
        <h2>Sources</h2>
        <ol>{source_links}</ol>
      </div>
    </article>"""


def render_editors_letter(letter, sources, image, opening_story):
    sections = []
    for section in letter["sections"]:
        body = []
        if heading := section.get("heading"):
            body.append(f"<h2>{escape(heading)}</h2>")
        for paragraph in section["paragraphs"]:
            text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escape(paragraph["text"]))
            body.append(f"<p>{text}</p>")
            if photo := paragraph.get("photo"):
                body.append(image(photo, documentary=True))
        sections.append("\n        ".join(body))

    prose = "\n        ".join(sections)
    references = "".join(f"<li>{publisher_link(sources[key])}</li>" for key in letter["sources"])
    return f"""
    <article class="editorial-article editors-letter" id="editors-letter">
      <header class="article-head">
        <h1>{escape(letter["title"])}</h1>
        <p class="letter-byline">By {escape(letter["byline"])}</p>
      </header>
      <div class="article-prose">
        {prose}
      </div>
      <footer class="letter-footer">
        <div class="linkrow">
          <a class="story-action" href="listen.html#compare-scenes">Compare house scenes</a>
          <a class="story-action" href="{story_url(opening_story)}">Continue with the LA listening guide ↗</a>
        </div>
        <details>
          <summary>Records and references</summary>
          <ul>{references}</ul>
        </details>
      </footer>
    </article>"""


def publisher_link(source):
    return f'<a href="{escape(source["url"], quote=True)}">{escape(source["title"])}</a>'
