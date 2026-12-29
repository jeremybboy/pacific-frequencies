"""Generate the static magazine and its reviewed assets without build dependencies."""
import argparse
from collections import defaultdict
from base64 import b64encode
from html import escape
import json
from pathlib import Path
import re
from shutil import copyfile
from urllib.parse import urlsplit

from editorial import (
    COLLECTION_GROUPS,
    EDITORS_LETTER_PAGE,
    article_photos,
    place_local_photos,
    render_article,
    render_artist_features,
    render_artist_list,
    render_artist_profile,
    render_contents,
    render_editors_letter,
    render_front,
    render_history_feature,
    story_url,
    subject_url,
)
from field_photos import load_field_photos, render_gallery, render_photo, render_reference_stories, render_tags
from validate_content import ROOT, load, validate


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def source_link(source, label=None):
    return link(source["url"], label or source["title"])


def notes_md(path):
    parts = []
    for line in (ROOT / path).read_text().splitlines():
        if line.startswith('# '):
            parts.append(f'<h3>{escape(line[2:])}</h3>')
        elif line.startswith('- '):
            parts.append(f'<p>• {escape(line[2:])}</p>')
        elif line.strip():
            formatted = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', escape(line))
            parts.append(f'<p>{formatted}</p>')
    return "".join(parts)


def render_image(photo, documentary=False, eager=False, full_link=False, subject_links=None):
    attributes = ['class="documentary-photo"'] if documentary else []
    if full_link:
        attributes.append(f'id="photo-{escape(photo["id"], quote=True)}"')
    if "photo_number" in photo:
        attributes.append(f'data-photo-number="{photo["photo_number"]}"')
    if reference_id := photo.get("reference_id"):
        attributes.append(f'data-photo-reference="{escape(reference_id, quote=True)}"')
    if caption_basis := photo.get("caption_basis"):
        attributes.append(f'data-caption-basis="{escape(caption_basis, quote=True)}"')
    if photo.get("date"):
        attributes.append(f'data-capture-date="{escape(photo["date"], quote=True)}"')
    classes = " " + " ".join(attributes) if attributes else ""
    loading = "eager" if eager else "lazy"
    width, height = photo["dimensions"]
    if "file" in photo:
        url = "photos/" + photo["file"]
        attribution = ""
        fallback = ""
    else:
        url = photo.get("preview_url", photo["url"])
        attribution = f'{escape(photo["creator"])} · {link(photo["license_url"], photo["rights"])} · {source_link(photo["source"], "Source")}'
        fallback = f'<div class="photo-fallback">{source_link(photo["source"], "View original photograph ↗")}</div>'
    credit = f' <span class="photo-credit">{attribution}</span>' if attribution else ""
    image_markup = f'''<img src="{escape(url, quote=True)}" alt="{escape(photo["alt"], quote=True)}"
        width="{width}" height="{height}" loading="{loading}" referrerpolicy="no-referrer" onerror="this.hidden=true">'''
    if full_link:
        image_markup = f'<a class="full-photograph" href="{escape(url, quote=True)}">{image_markup}</a>'
    return f'''<figure{classes}>
      <div class="photo-frame">{fallback}{image_markup}</div>
      <figcaption>{escape(photo["caption"])}{credit}{render_tags(photo.get("tags", []), subject_links)}</figcaption>
    </figure>'''

def media_view(item, sources):
    source = sources[item["source_id"]]
    if item["display"] == "remote_image":
        return render_image({**item, "source": source})
    label = "Watch on YouTube ↗" if item["display"] == "video" else "View at source ↗"
    return f'''<article class="media-item">
      <h3>{escape(item["title"])}</h3><p>{escape(item["caption"])}</p>
      <div class="meta">{escape(item["creator"])} · {source_link(source, label)}</div>
    </article>'''


def contextual_links(items, sources):
    if not items:
        return ""
    links = "".join(
        f'<li><span class="meta">{escape(item["format"])}</span> {source_link(sources[item["source_id"]])}'
        f'<p>{escape(item["why"])}</p></li>' for item in items
    )
    return f'<ul class="context-links" role="list">{links}</ul>'


def archive_entry(entry, data, entities, sources, media, items, photo):
    relations = [r for r in data["relationships"] if entry["id"] in (r["from_id"], r["to_id"])]
    evidence = "".join(f'<li>{source_link(sources[key])} <span class="meta">{escape(sources[key]["publisher"])}</span></li>'
                       for key in entry["sources"])
    related_items = []
    related_names = {}
    for relation in relations:
        target = relation["to_id"] if relation["from_id"] == entry["id"] else relation["from_id"]
        target_link = link(subject_url(entities[target]), entities[target]["name"])
        if relation["status"] == "documented":
            related_names[target] = target_link
        evidence_links = ", ".join(source_link(sources[key], "source") for key in relation["sources"])
        related_items.append(
            f'<li>{target_link} · {escape(relation["type"].replace("_", " "))}'
            f'<br>{escape(relation["explanation"])} ({evidence_links})</li>'
        )
    related = f'<h4>Connections</h4><ul>{"".join(related_items)}</ul>' if related_items else ""
    contextual_sources = {item["source_id"] for item in items}
    if profile := entry.get("profile"):
        contextual_sources.add(profile["source"])
    actions = [source_link(sources[key]) for key in entry["links"] if key not in contextual_sources]
    actions.extend(
        link(("listen.html" if media[key]["display"] == "video" else "archive.html") + "#media-" + key,
             media[key]["title"])
        for key in entry["media"] if media[key]["source_id"] not in contextual_sources
    )
    if photo:
        actions.append(link("photos.html#photo-" + photo["id"], "Photo · " + photo["title"]))
    action_row = f'<div class="linkrow">{" ".join(actions)}</div>' if actions else ""
    related_row = ""
    if related_names:
        related_links = " · ".join(related_names.values())
        related_row = f'<p class="entry-related"><span class="meta">Related</span> {related_links}</p>'
    material = contextual_links(items, sources)
    profile_link = render_artist_profile(entry, sources)
    field_note = ""
    if note := entry.get("field_note"):
        field_note = f'<aside class="artist-note"><h4>Harold’s notes</h4><p>{escape(note)}</p></aside>'
    search = " ".join(entry[key] for key in ("name", "type", "section", "region", "era", "summary"))
    search += " " + " ".join(entry["aliases"])
    return f'''<article class="entry" id="{entry["id"]}" data-search="{escape(search, quote=True)}" data-section="{entry["section"]}">
      <p class="kicker">{escape(entry["type"])}</p><h3>{escape(entry["name"])}</h3>
      <div class="meta">{escape(entry["region"])}<br>{escape(entry["era"])}</div>
      <p>{escape(entry["summary"])}</p>{profile_link}{field_note}{material}{action_row}{related_row}
      <details><summary>Sources ({len(entry["sources"])}) · Connections ({len(relations)})</summary>
      <ul>{evidence}</ul>{related}<p class="meta">Source reviewed {escape(entry["last_verified"])}.</p></details>
    </article>'''


def entry_context(data):
    context = defaultdict(list)
    for group in data["reading_room"]:
        for item in group["items"]:
            for subject in item["contexts"]:
                context[subject].append(item)
    photo_by_subject = {}
    for photo in data["public_photos"]:
        for tag in photo.get("tags", []):
            if subject := tag.get("entity"):
                photo_by_subject.setdefault(subject, photo)
    return context, photo_by_subject


def render_archive(data, entities, sources, media, photos, context, photo_by_subject):
    parts = [render_contents(data["sections"], entities, data["stories"])]
    options = "".join(f'<option value="{section["id"]}">{escape(section["title"])}</option>' for section in data["sections"])
    parts.append(f'''<div class="filter" hidden id="filters"><label for="q">Find an entry</label>
      <input type="search" id="q" placeholder="Artist, shop, location, record…">
      <label for="filter-section">Section</label><select id="filter-section"><option value="">All</option>{options}</select>
      <button id="reset" type="button">Clear</button><span class="search-state" id="search-state" aria-live="polite"></span></div>''')
    for section in data["sections"]:
        section_id = section["id"]
        parts.append(f'<section id="{section_id}" class="section editorial"><div class="sectionhead"><h2>{escape(section["title"])}</h2><p>{escape(section["intro"])}</p></div>')
        if context[section_id]:
            parts.append(contextual_links(context[section_id], sources))
        if photos:
            parts.append(render_reference_stories(photos, section_id) + render_gallery(photos, section_id))
        if section_id in {"sound-lab", "field-notes"}:
            parts.append('<div class="feature">' + notes_md(f'content/{section_id}.md') + '</div>')
        entries = "".join(
            archive_entry(row, data, entities, sources, media, context[row["id"]], photo_by_subject.get(row["id"]))
            for row in data["entities"] if row["section"] == section_id
        )
        parts.append('<div class="entries">' + entries + '</div></section>')
    media_rows = "".join(f'<div id="media-{item["id"]}">{media_view(item, sources)}</div>'
                         for item in media.values() if item["display"] != "video")
    parts.append(f'<section id="visual-library" class="section"><h2>Media library</h2><div class="watch-grid">{media_rows}</div></section>')
    source_rows = "".join(f'<li>{source_link(row)}<br><span class="meta">{escape(row["publisher"])} · {escape(row["kind"])}</span></li>' for row in sources.values())
    backlog = []
    for row in data["backlog"]:
        value = link("#" + row["entity_id"], row["name"]) if "entity_id" in row else escape(row["name"])
        backlog.append(f'<li>{value} <span class="meta">· {escape(row["category"])} · {escape(row["status"].replace("_", " "))}</span></li>')
    parts.append(f'''<section id="archive" class="archive"><h2>Sources and research leads</h2>
      <details><summary>Source directory ({len(sources)})</summary><ol class="source-list">{source_rows}</ol></details>
      <details><summary>Original research intake ({len(backlog)} leads)</summary><ul>{"".join(backlog)}</ul></details>
    </section>''')
    return "".join(parts)


def render_collection(page, title, homepage, stories, entities, sources, entry_view, image):
    if page in {"venues", "collectives"}:
        history = stories[homepage["event_history"]]
        if page == "venues":
            reports = [(stories[card["story"]], card["title"]) for card in homepage["events"]
                       if card["category"] in {"Venue", "Festival"} and "story" in card]
            opening = render_history_feature(history, image)
        else:
            reports = [(stories[card["story"]], card["title"]) for card in homepage["events"]
                       if card["category"] == "Organizer" and "story" in card]
            reports.append((history, history["title"]))
            opening = ""
        links = "".join(f'<li>{link(story_url(story), label)}</li>' for story, label in reports)
        opening += f'<section class="collection-opening"><h2>Field reports</h2><ul>{links}</ul></section>'
    elif page in homepage["shop_stories"]:
        reading = (stories[key] for key in homepage["shop_stories"][page])
        links = " ".join(link(story_url(story), story["title"]) for story in reading)
        opening = f'<div class="linkrow collection-opening">{links}</div>'
    else:
        features = render_artist_features(homepage["featured_artists"], entities)
        ordered = sorted((entry for entry in entities.values() if entry["type"] == "artist"),
                         key=lambda entry: entry["name"].casefold())
        artists = render_artist_list([{"name": entry["name"], "entity": entry["id"]} for entry in ordered],
                                     entities, sources)
        opening = f'{features}<details class="collection-opening"><summary>Artist index</summary>{artists}</details>'

    groups = []
    for label, kinds in COLLECTION_GROUPS[page].items():
        entries = [entry for entry in entities.values() if entry["type"] in kinds]
        if page != "artists":
            entries.sort(key=lambda entry: entry["name"].casefold())
        profiles = "".join(entry_view(entry) for entry in entries)
        groups.append(f'<section class="collection-group"><h2>{escape(label)}</h2>'
                      f'<div class="entries">{profiles}</div></section>')
    return f'<div class="destination subject-collection"><h1>{escape(title)}</h1>{opening}{"".join(groups)}</div>'


def render_source_index():
    return """
    <section id="reading-room" class="destination">
      <h1>Source notes</h1>
      <p>Find interviews, records and films alongside the artists, shops and events they cover.</p>
      <div class="linkrow">
        <a href="artists.html">Artists</a>
        <a href="vinyl-shops.html">Vinyl Shops</a>
        <a href="synth-shops.html">Synth Shops</a>
        <a href="collectives.html">Collectives</a>
        <a href="venues.html">Venues</a>
        <a href="listen.html">West Coast DNA</a>
        <a href="archive.html#archive">Source directory</a>
      </div>
    </section>"""


def render_photo_archive(photos, subject_links):
    subjects = (
        ("music", "Record bins and shops"),
        ("scenes", "Parties and spaces"),
        ("people", "Behind the decks"),
        ("sound-lab", "Sound systems and instruments"),
        ("culture", "City and coast"),
        ("field-notes", "Field notes"),
    )
    groups = [(section, title, [photo for photo in photos if photo["section"] == section])
              for section, title in subjects]
    links = []
    sections = []
    for section, title, rows in groups:
        if not rows:
            continue
        anchor = f"photos-{section}"
        links.append(link("#"+anchor, title))
        figures = "".join(render_image(photo, documentary=True, full_link=True, subject_links=subject_links)
                          for photo in rows)
        sections.append(f'''<section id="{anchor}" class="photograph-group">
          <h2>{escape(title)}</h2><div class="photograph-grid">{figures}</div></section>''')
    return f'''<div class="destination photo-archive">
      <h1>Photo archive</h1>
      <nav class="photograph-index" aria-label="Photo subjects">{"".join(links)}</nav>
      {"".join(sections)}
    </div>'''


def featured_record(release, sources, image):
    if not release:
        return ""
    source = sources[release["source"]]
    title = escape(release["title"])
    return f'''<section class="record-feature" id="featured-record">
      {image(release["photo"], documentary=True)}
      <div><p class="story-label">On vinyl · {escape(source["publisher"])}</p>
        <h2>{title}</h2><p>{escape(release["note"])}</p>
        <div class="record-actions">{source_link(source, "▶ Listen on Bandcamp ↗")}</div>
      </div></section>'''


def render_scene_comparison(comparison, sources):
    rows = []
    for row in comparison["rows"]:
        records = []
        for record in row["records"]:
            url = escape(sources[record["source"]]["url"], quote=True)
            artist = escape(record["artist"])
            title = escape(record["title"])
            records.append(f'<li><a href="{url}">{artist} · <cite>{title}</cite></a></li>')
        rows.append(f"""
        <tr role="row">
          <th scope="row" role="rowheader">{escape(row["place"])}</th>
          <td role="cell"><strong>{escape(row["style"])}</strong><p>{escape(row["cue"])}</p></td>
          <td role="cell"><ul role="list">{"".join(records)}</ul></td>
        </tr>""")
    return f"""
      <section class="section comparison-section" id="compare-scenes">
        <h2 id="comparison-heading">{escape(comparison["title"])}</h2>
        <p class="journey-intro">{escape(comparison["intro"])}</p>
        <table class="scene-comparison" role="table" aria-labelledby="comparison-heading">
          <thead role="rowgroup">
            <tr role="row">
              <th scope="col" role="columnheader">Place</th>
              <th scope="col" role="columnheader">Scene &amp; technique</th>
              <th scope="col" role="columnheader">Start listening</th>
            </tr>
          </thead>
          <tbody role="rowgroup">{"".join(rows)}
          </tbody>
        </table>
      </section>"""


def render_listen(data, entities, sources, media, image, opening_story):
    journey = data["journey"]
    tracks = []
    for step in journey["steps"]:
        entry = entities[step["id"]]
        release = sources[entry["links"][0]]
        platform = urlsplit(release["url"]).hostname or ""
        if platform.endswith(".bandcamp.com"):
            label = "Cover & listening on Bandcamp ↗"
        elif platform in {"www.youtube.com", "youtu.be"}:
            label = "Watch on YouTube ↗"
        elif platform == "music.apple.com":
            label = "Listen on Apple Music ↗"
        else:
            label = "Listen at source ↗"
        more = " ".join(source_link(sources[source_id]) for source_id in entry["links"][1:])
        tracks.append(f'''<article class="track-row" id="listen-{entry["id"]}">
          <div><p class="story-label">{escape(step["lens"])}</p><h3>{escape(entry["name"])}</h3></div>
          <div class="track-action">{source_link(release, label)}
          <details><summary>Listening notes</summary><p>{escape(step["note"])}</p>{more}
          <p>{link("archive.html#" + entry["id"], "Archive entry ↗")}</p></details></div></article>''')
    videos = "".join(f'<div id="media-{item["id"]}">{media_view(item, sources)}</div>'
                     for item in media.values() if item["display"] == "video")
    routes = [link("#production-notes", "Production notes"), link("#journey", "Listening guide")]
    if opening_story.get("listening"):
        routes.append(link(story_url(opening_story) + "#start-listening", "What I hear in LA house ↗"))
    production = []
    for note in journey["production_notes"]:
        picks = " · ".join(source_link(sources[key]) for key in note["sources"])
        production.append(f'<li><h3>{escape(note["title"])}</h3><p>{escape(note["text"])}</p><p>{picks}</p></li>')
    return f'''<div class="destination">
      <h1>West Coast DNA</h1>
      <div class="linkrow listen-opening">{"".join(routes)}</div>{render_scene_comparison(journey["comparison"], sources)}
      <section class="section" id="production-notes"><h2>Production notes</h2>
        <ul class="production-notes" role="list">{"".join(production)}</ul>
      </section>
      {featured_record(journey.get("featured_release"), sources, image)}
      <section class="journey" id="journey"><h2>{escape(journey["title"])}</h2>
        <p class="journey-intro">{escape(journey["intro"])}</p><div class="track-list">{"".join(tracks)}</div></section>
      <section class="section" id="watch"><h2>Watch</h2><div class="watch-grid">{videos}</div></section>
    </div>'''


def render_page(title, body, css, font_license, page_name, private, script="", home_url="index.html"):
    choices = (
        (EDITORS_LETTER_PAGE, "About"),
        ("artists.html", "Artists"),
        ("vinyl-shops.html", "Vinyl Shops"),
        ("synth-shops.html", "Synth Shops"),
        ("collectives.html", "Collectives"),
        ("venues.html", "Venues"),
        ("listen.html", "West Coast DNA"),
        ("archive.html", "Archive"),
    )
    nav = "".join(
        f'<a href="{escape(url, quote=True)}"'
        f'{" class=story-action" if url == EDITORS_LETTER_PAGE else ""}'
        f'{" aria-current=page" if url == page_name else ""}>{label}</a>'
        for url, label in choices
    )
    if page_name == "index.html":
        name = '<h1>Pacific Frequencies</h1>'
        mast_class = "masthead"
    else:
        name = link(home_url, "Pacific Frequencies")
        mast_class = "masthead masthead-compact"
    notice = '<p class="private-notice">PHOTO EDITION / PRIVATE PREVIEW</p>' if private else ""
    page_title = "Pacific Frequencies" if page_name == "index.html" else f"{title} | Pacific Frequencies"
    script_tag = f"<script>{script}</script>" if script else ""
    return f'''<!doctype html>
<html lang="en">
<head>
 <meta charset="utf-8">
 <meta name="viewport" content="width=device-width, initial-scale=1">
 <meta name="description" content="An independent magazine on California electronic music, records, people and scenes.">
 <title>{escape(page_title)}</title><style>{css}</style>
</head>
<body>
 <a class="skip" href="#main">Skip to content</a>
 <header class="magazine-header" id="top"><div class="mast">
  <div class="{mast_class}">{name}</div><nav aria-label="Editorial sections">{nav}</nav>
 </div></header>
 <main id="main">{notice}{body}</main>
 <footer class="foot"><p>Pacific Frequencies · An independent publication by Harold Al Souk</p>
 <div class="small">Editorial references: {link("https://www.durevie.paris/", "Dure Vie")} · {link("https://trommelmusic.com/", "Trommel")} · {link("https://ra.co/", "Resident Advisor")}</div></footer>
 {script_tag}<!--
{font_license}--></body></html>'''


def build(output, field_photos=False):
    if field_photos and output.resolve().is_relative_to((ROOT / "site").resolve()):
        raise ValueError("Private photograph preview cannot overwrite the public site build")
    data = load()
    if errors := validate(data):
        raise ValueError("\n".join(errors))
    entities = {entry["id"]: entry for entry in data["entities"]}
    subject_links = {key: subject_url(entry) for key, entry in entities.items()}
    sources = {source["id"]: source for source in data["sources"]}
    media = {item["id"]: item for item in data["media"]}
    public_photos = {photo["id"]: photo for photo in data["public_photos"]}
    sections = {section["id"]: section["title"] for section in data["sections"]}
    photos = load_field_photos(data["entities"]) if field_photos else []
    stories = data["stories"]
    stories_by_id = {story["id"]: story for story in stories}
    context, photo_by_subject = entry_context(data)
    local_photos, remaining = place_local_photos(photos, stories, ROOT / "private")

    def image(photo_id, documentary=False, eager=False):
        if photo_id in public_photos:
            photo = public_photos[photo_id]
        else:
            record = media[photo_id]
            photo = {**record, "source": sources[record["source_id"]]}
        return render_image(photo, documentary, eager, subject_links=subject_links)

    font_dir = ROOT / "frontend/fonts"
    font = b64encode((font_dir / "instrument-sans-latin.woff2").read_bytes()).decode("ascii")
    font_license = (font_dir / "instrument-sans-OFL.txt").read_text()
    css = f'@font-face {{font-family: "Instrument Sans";src: url(data:font/woff2;base64,{font}) format("woff2");font-weight: 400 700;font-display: swap;}}\n'
    css += "".join((ROOT / "frontend" / file).read_text() for file in ("styles.css", "editorial.css"))
    if photos:
        css += (ROOT / "frontend/field-photos.css").read_text()

    def write(name, title, body, script="", extra_css=""):
        path = output if name == "index.html" else output.with_name(name)
        page = render_page(title, body, css + extra_css, font_license, name, field_photos, script, output.name)
        path.write_text(page, encoding="utf-8")

    home = render_front(data["homepage"], stories, entities, sources, local_photos, image)
    legacy = {section_id: f"archive.html#{section_id}" for section_id in sections}
    legacy.update(subject_links)
    legacy.update({"home-listening":"listen.html","archive":"archive.html#archive","visual-library":"archive.html#visual-library",
                   "reading-room":"reading-room.html","journey":"listen.html#journey","watch":"listen.html#watch"})
    legacy.update({"story-" + story["id"]: story_url(story) for story in stories})
    legacy.update({"media-" + key: ("listen.html" if item["display"] == "video" else "archive.html") + "#media-" + key
                   for key, item in media.items()})
    redirects = f'const routes={json.dumps(legacy)};const previous=location.hash.slice(1);if(!document.getElementById(previous)&&Object.hasOwn(routes,previous))location.replace(routes[previous]);'
    output.parent.mkdir(parents=True, exist_ok=True)
    assets = output.parent / "photos"
    assets.mkdir(exist_ok=True)
    for photo in public_photos.values():
        copyfile(ROOT / "frontend/public-photos" / photo["file"], assets / photo["file"])
    write("index.html", "", home, redirects)
    letter = data["editors_letter"]
    letter_css = (ROOT / "frontend/editors-letter.css").read_text()
    write(EDITORS_LETTER_PAGE, letter["title"], render_editors_letter(letter, sources, image, stories[0]), extra_css=letter_css)
    write("photos.html", "Photo archive", render_photo_archive(data["public_photos"], subject_links))
    comparison_css = (ROOT / "frontend/listening-comparison.css").read_text()
    write("listen.html", "West Coast DNA", render_listen(data, entities, sources, media, image, stories[0]),
          extra_css=comparison_css)
    write("reading-room.html", "Source notes", render_source_index())
    write("archive.html", "Archive", render_archive(data, entities, sources, media, remaining, context, photo_by_subject),
          (ROOT / "frontend/main.js").read_text())

    def entry_view(entry):
        key = entry["id"]
        return archive_entry(entry, data, entities, sources, media, context[key], photo_by_subject.get(key))

    for page, title in (("vinyl-shops", "Vinyl Shops"), ("synth-shops", "Synth Shops"),
                        ("collectives", "Collectives"), ("venues", "Venues"), ("artists", "Artists")):
        body = render_collection(page, title, data["homepage"], stories_by_id, entities, sources, entry_view, image)
        write(page + ".html", title, body)
    for position, story in enumerate(stories):
        next_story = stories[position + 1] if position + 1 < len(stories) else None
        photographs = article_photos(story, local_photos, image)
        if position == 0:
            photographs += "".join(render_photo(photo, editorial=True) for photo in remaining if photo["section"] == "hero")
        body = render_article(story, next_story, sections, entities, sources, photographs, output.name, image,
                              stories_by_id)
        write(story_url(story), story["title"], body)
    print(f"Built magazine at {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-field-photos", action="store_true", help="Include the local photo collection for private review")
    parser.add_argument("--output", type=Path, help="Homepage output path; companion pages are built beside it")
    args = parser.parse_args()
    destination = ROOT / ("private/preview/index.html" if args.with_field_photos else "site/index.html")
    build(args.output or destination, args.with_field_photos)
