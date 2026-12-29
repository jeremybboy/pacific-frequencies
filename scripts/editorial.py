"""Render the magazine cover and editorial features using canonical archive records."""
from html import escape
import json

from field_photos import render_photo


def place_local_photos(photos, stories, private_dir):
    if not photos:
        return {}, []

    cover, lead_story = [photo["id"] for photo in photos if photo["section"] == "hero"]
    assignments = {("cover", stories[0]["id"]): cover, ("articles", stories[0]["id"]): lead_story}
    config_path = private_dir / "editorial-photos.json"
    if config_path.is_file():
        config = json.loads(config_path.read_text())
        assignments[("cover", stories[0]["id"])] = config.get("cover", cover)
        for placement in ("features", "articles"):
            assignments.update(((placement, story_id), photo_id)
                               for story_id, photo_id in config.get(placement, {}).items())

    by_id = {photo["id"]: photo for photo in photos}
    allowed = {("cover", stories[0]["id"])}
    allowed.update(("features", story["id"]) for story in stories[1:])
    allowed.update(("articles", story["id"]) for story in stories)
    selected = set(assignments.values())
    if not set(assignments) <= allowed or not selected <= by_id.keys() or len(selected) != len(assignments):
        raise ValueError("Local editorial photo assignments must use distinct photos and valid story placements")

    placed = {key: by_id[photo_id] for key, photo_id in assignments.items()}
    remaining = [photo for photo in photos if photo["id"] not in selected]
    return placed, remaining


def story_url(story):
    return "#story-" + story["id"]


def editorial_photo(story, placement, local_photos, media, image):
    photo = local_photos.get((placement, story["id"]))
    if photo:
        return render_photo(photo, editorial=True)
    return image(media[story["image"]], documentary=True, eager=placement == "cover")


def render_front(stories, sections, local_photos, media, image):
    cover, *features = stories
    cover_image = editorial_photo(cover, "cover", local_photos, media, image)
    featured = []
    for story in features:
        feature_image = editorial_photo(story, "features", local_photos, media, image)
        featured.append(f"""
        <article class="feature-teaser">
          {feature_image}
          <div class="teaser-copy">
            <p class="story-label">{escape(sections[story["section"]])}</p>
            <h3><a href="{story_url(story)}">{escape(story["title"])}</a></h3>
            <p>{escape(story["intro"])}</p>
          </div>
        </article>""")
    feature_section = ""
    if featured:
        feature_section = f"""
    <section class="featured-stories" id="featured">
      <h2>Featured stories</h2>
      <div class="featured-grid">{"".join(featured)}</div>
    </section>"""
    return f"""
    <section class="cover-story" id="cover">
      {cover_image}
      <div class="cover-copy">
        <p class="story-label">Cover story · {escape(sections[cover["section"]])}</p>
        <h2><a href="{story_url(cover)}">{escape(cover["title"])}</a></h2>
        <p>{escape(cover["intro"])}</p>
        <a class="story-action" href="{story_url(cover)}">Read the cover story <span aria-hidden="true">↘</span></a>
      </div>
    </section>{feature_section}"""



def render_contents(sections, entities):
    items = []
    for section in sections:
        title = escape(section["title"])
        entry = entities.get(section.get("featured_entity"))
        pick = (
            f'<a href="#{entry["id"]}">{escape(entry["name"])}</a>'
            if entry else escape(section.get("index_text", ""))
        )
        detail = f"<p>{pick}</p>" if pick else ""
        items.append(f'<li><h3><a href="#{section["id"]}">{title}</a></h3>{detail}</li>')
    return f"""
    <section class="issue-contents" aria-labelledby="issue-contents">
      <h2 id="issue-contents">In this edition</h2>
      <ul>{"".join(items)}</ul>
    </section>"""


def render_articles(stories, sections, entities, sources, local_photos, remaining_photos, media, image):
    articles = []
    return_url = "#featured" if len(stories) > 1 else "#cover"
    for position, story in enumerate(stories):
        story_id = "story-" + story["id"]
        photo = editorial_photo(story, "articles", local_photos, media, image)
        if position == 0:
            photo += "".join(render_photo(row, editorial=True)
                             for row in remaining_photos if row["section"] == "hero")
        reference_ids = list(dict.fromkeys(source_id for paragraph in story["body"]
                                           for source_id in paragraph["sources"]))
        numbers = {source_id: number for number, source_id in enumerate(reference_ids, 1)}
        evidence = []
        for paragraph in story["body"]:
            citations = []
            for source_id in paragraph["sources"]:
                number = numbers[source_id]
                source_title = escape(sources[source_id]["title"], quote=True)
                citations.append(
                    f'<a href="#{story_id}-source-{number}" aria-label="Source {number}: {source_title}">{number}</a>'
                )
            evidence.append(f'<p>{escape(paragraph["text"])} <sup>{", ".join(citations)}</sup></p>')
        source_links = []
        for number, source_id in enumerate(reference_ids, 1):
            source = sources[source_id]
            source_links.append(f'<li id="{story_id}-source-{number}">{publisher_link(source)}</li>')
        media_links = "".join(
            f'<li><span class="story-label">{escape(item["kind"])}</span> {publisher_link(sources[item["source"]])}</li>'
            for item in story["links"]
        )
        related_links = "".join(
            f'<li><a href="#{record}">{escape(entities[record]["name"])}</a></li>' for record in story["related"]
        )
        next_story = stories[position + 1] if position + 1 < len(stories) else None
        next_link = (
            f'<p class="next-story"><span class="story-label">Next story</span> '
            f'<a href="{story_url(next_story)}">{escape(next_story["title"])}</a></p>' if next_story else ""
        )
        articles.append(f"""
        <article class="editorial-article" id="{story_id}">
          <header class="article-head">
            <a href="{return_url}" class="article-return">← In this edition</a>
            <p class="story-label">{escape(sections[story["section"]])} · {escape(story["kind"])}</p>
            <h2>{escape(story["title"])}</h2>
            <p class="article-deck">{escape(story["intro"])}</p>
          </header>
          <div class="article-photographs">{photo}</div>
          <div class="article-layout">
            <div class="article-prose">{"".join(evidence)}</div>
            <aside class="article-aside" aria-label="Sources and related material">
              <h3>Read, listen and watch</h3>
              <ul>{media_links}</ul>
              <h3>Related in the archive</h3>
              <ul>{related_links}</ul>
            </aside>
          </div>
          <div class="article-sources">
            <h3>Sources</h3>
            <ol>{"".join(source_links)}</ol>{next_link}
          </div>
        </article>""")
    return f'<section aria-label="Editorial articles" class="longreads">{"".join(articles)}</section>'


def publisher_link(source):
    return f'<a href="{escape(source["url"], quote=True)}">{escape(source["title"])}</a>'
