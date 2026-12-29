"""Local-only photograph overlay. Public builds never read private assets."""
import base64
import hashlib
import json
from html import escape
from pathlib import Path
from validate_content import ROOT

SECTIONS = {'hero','culture','music','people','scenes','sound-lab','field-notes'}


def load_field_photos(entities=()):
    """Validate the owner-supplied local curation and check derivative integrity."""
    root = (ROOT / 'private').resolve()
    path = root / 'field-photos.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    rows = data['photos']
    ids = set()
    targets = {}
    for entity in entities:
        for label in (entity["name"], *entity["aliases"]):
            targets.setdefault(label.casefold(), set()).add(entity["id"])
    for row in rows:
        required = ('id','title','section','caption','alt','asset','creator','rights',
                    'original_filename','original_sha256','derivative_sha256','dimensions','transformation')
        if any(not row.get(k) for k in required):
            raise ValueError('Incomplete field photograph metadata')
        if row['id'] in ids or row['section'] not in SECTIONS:
            raise ValueError('Invalid or duplicate field photograph ID: '+row['id'])
        ids.add(row['id'])
        if row.get('publication_status') != 'private_review':
            raise ValueError('Unexpected photo publication status')
        asset = (root / row['asset']).resolve()
        if not asset.is_relative_to(root / 'photos') or asset.suffix != '.webp':
            raise ValueError('Photo asset must be inside private/photos')
        content = asset.read_bytes()
        if hashlib.sha256(content).hexdigest() != row['derivative_sha256']:
            raise ValueError('Photo integrity check failed: '+row['id'])
        if not (content[:4] == b'RIFF' and content[8:12] == b'WEBP'):
            raise ValueError('Photo asset is not WebP: '+row['id'])
        if len(row['dimensions']) != 2 or min(row['dimensions']) <= 0:
            raise ValueError('Invalid dimensions: '+row['id'])
        row["tags"] = []
        for label in dict.fromkeys((row.get("associated_entities") or []) + (row.get("associated_people") or [])):
            match = targets.get(label.casefold(), set())
            row["tags"].append({"label": label, **({"entity": next(iter(match))} if len(match) == 1 else {})})
        row['data_uri'] = 'data:image/webp;base64,'+base64.b64encode(content).decode('ascii')
    if len([r for r in rows if r['section']=='hero']) != 2:
        raise ValueError('Private preview requires two curated cover images')
    return rows


def render_tags(tags, subject_links=None):
    if not tags:
        return ""
    rendered = []
    for tag in tags:
        label = escape(tag["label"])
        entity = tag.get("entity")
        if entity:
            url = (subject_links or {}).get(entity, f"archive.html#{entity}")
            rendered.append(f'<a href="{escape(url, quote=True)}">{label}</a>')
        else:
            rendered.append(label)
    return '<small class="photo-tags">' + " · ".join(rendered) + '</small>'


def render_photo(row, editorial=False):
    title = escape(row['title']); caption = escape(row['caption']); alt = escape(row['alt'],quote=True)
    width,height = row['dimensions']; cls = 'field-photo'
    if editorial:
        cls += ' documentary-photo'
    loading = 'eager'
    credit = ('Context supplied by Harold Al Souk / private review' if row.get('caption_status') == 'owner_supplied' else
              'Supplied reference / rights pending' if row.get('story') or row.get('caption_status') == 'reference_context_pending' else
              'User-supplied collection / private review')
    if editorial:
        credit = (row.get('creator') or 'Photographer not confirmed') + ' · ' + credit
    context = ''.join(f'<small><a href="{escape(s["url"],quote=True)}">Context source ↗</a>: {escape(s["supports"])}</small>' for s in row.get('context_sources',[]) if s.get('url','').startswith('https://') and s.get('supports'))
    tags = render_tags(row.get("tags", []))
    return (f'<figure class="{cls}"><img class="field-image" src="{row["data_uri"]}" '
            f'alt="{alt}" width="{width}" height="{height}" loading="{loading}" decoding="auto">'
            f'<figcaption><strong>{title}</strong><span>{caption}</span>'
            f'<small>{escape(credit)}</small>{tags}{context}</figcaption></figure>')


def render_gallery(rows, section):
    chosen = [r for r in rows if r['section']==section and not r.get('story')]
    if not chosen: return ''
    return ('<div class="field-gallery"><div class="photo-section-label">Field photography</div><div class="photo-grid">'+
            ''.join(render_photo(r) for r in chosen)+'</div></div>')


def render_reference_stories(rows, section):
    if section != 'scenes': return ''
    stories = [('agora','Agora Records'),('yoon','YOON Fest'),('perfect-circuit','Perfect Circuit')]
    out = []
    for key,title in stories:
        images = [r for r in rows if r.get('story') == key]
        if not images:
            continue
        out.append(f'<section class="reference-story" aria-label="{title} reference images"><div class="photo-section-label">Private reference</div><h3><a href="archive.html#{key}">{title}</a></h3><div class="photo-grid">'+''.join(render_photo(r) for r in images)+'</div></section>')
    return ''.join(out)
