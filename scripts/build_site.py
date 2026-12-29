"""Generate one portable, accessible static page, with no build dependencies."""
from pathlib import Path
from html import escape as esc
from base64 import b64encode
import re
import argparse
from editorial import place_local_photos, render_articles, render_contents, render_front
from field_photos import load_field_photos,render_gallery,render_reference_stories
from validate_content import load,validate,ROOT

def a(url,label,cls=''):
 return f'<a class="{esc(cls)}" href="{esc(url,quote=True)}">{esc(label)}</a>'
def text(s): return esc(s)
def notes_md(path):
 # This small renderer only supports the deliberately simple notebook format.
 s=(ROOT/path).read_text();parts=[]
 for line in s.splitlines():
  if line.startswith('# '):parts.append(f'<h3>{text(line[2:])}</h3>')
  elif line.startswith('- '):parts.append(f'<p>• {text(line[2:])}</p>')
  elif line.strip():parts.append('<p>'+re.sub(r'\*\*(.*?)\*\*',r'<strong>\1</strong>',text(line))+'</p>')
 return ''.join(parts)
def build(output, field_photos=False):
 photos=load_field_photos() if field_photos else []
 if field_photos and output.resolve().is_relative_to((ROOT/'site').resolve()):
  raise ValueError('Private photograph preview cannot overwrite the public site build')
 d=load();err=validate(d)
 if err: raise ValueError('\n'.join(err))
 E={e['id']:e for e in d['entities']}; S={s['id']:s for s in d['sources']}; M={m['id']:m for m in d['media']}
 sections = {section['id']: section['title'] for section in d['sections']}
 local_photos, remaining_photos = place_local_photos(photos, d['stories'], ROOT/'private')
 def src(sid,label=None):s=S[sid];return a(s['url'],label or s['title'])
 def image(m, documentary=False, eager=False):
  figure_class = ' class="documentary-photo"' if documentary else ''
  loading = 'eager' if eager else 'lazy'
  photo_url = m.get('preview_url', m['url'])
  dimensions = ''
  if 'dimensions' in m:
   width, height = m['dimensions']
   dimensions = f' width="{width}" height="{height}"'
  return f'''<figure{figure_class}>
   <div class="photo-frame">
    <div class="photo-fallback"><span>{text(m['title'])}</span>{src(m['source_id'],'View original photograph ↗')}</div>
    <img src="{esc(photo_url,quote=True)}" alt="{esc(m['alt'],quote=True)}"{dimensions} loading="{loading}" referrerpolicy="no-referrer" onerror="this.hidden=true">
   </div>
   <figcaption>{text(m['caption'])} {text(m['creator'])} · {a(m['license_url'],m['rights'])} · {src(m['source_id'],'Source')}</figcaption>
  </figure>'''
 def media_view(m):
  if m['display']=='remote_image':return image(m)
  if m['display']=='video':
   return f'''<article class="media-item"><h3>{text(m['title'])}</h3><p>{text(m['caption'])}</p><div class="meta">{text(m['creator'])} · {src(m['source_id'],'Watch on YouTube ↗')}</div></article>'''
  return f'''<article class="media-item"><div class="kicker">Original source</div><h4>{text(m['title'])}</h4><p>{text(m['caption'])}</p><div class="meta">{text(m['creator'])} · {src(m['source_id'],'View media ↗')}</div></article>'''
 def card(e):
  relations=[r for r in d['relationships'] if e['id'] in (r['from_id'],r['to_id'])]
  evid=''.join(f'<li>{src(s)} <span class="meta">{text(S[s]["publisher"])}</span></li>' for s in e['sources'])
  rels=''.join(f'<li>{a("#"+(r["to_id"] if r["from_id"]==e["id"] else r["from_id"]),E[r["to_id"] if r["from_id"]==e["id"] else r["from_id"]]["name"])} · {text(r["type"].replace("_"," "))}<br>{text(r["explanation"])} ({", ".join(src(s,"source") for s in r["sources"])})</li>' for r in relations)
  links=''.join(src(s,'Listen / visit ↗' if len(e['links'])==1 else S[s]['title']+' ↗')+' ' for s in e['links'])
  med=''.join(a('#media-'+m,'Media ↘')+' ' for m in e['media'])
  key=' '.join([e['name'],e['type'],e['section'],e['region'],e['era'],e['summary'],*e['aliases']])
  return f'''<article class="entry" id="{e['id']}" data-search="{esc(key,quote=True)}" data-section="{e['section']}"><div class="kicker">{text(e['type'])}</div><h3>{text(e['name'])}</h3><div class="meta">{text(e['region'])}<br>{text(e['era'])}</div><p>{text(e['summary'])}</p><div class="linkrow">{links}{med}</div><details><summary>Sources ({len(e['sources'])}) · Connections ({len(relations)})</summary><ul>{evid}</ul>{'<h4>Connections</h4><ul>'+rels+'</ul>' if rels else ''}<p class="meta">Source reviewed {e['last_verified']}; not a comprehensive biography.</p></details></article>'''
 nav=''.join(a('#'+s['id'],s['title']) for s in d['sections'])+a('#journey','Listen')+a('#watch','Watch')+a('#reading-room','Reading Room')+a('#archive','Archive')
 font_dir = ROOT/'frontend/fonts'
 font = b64encode((font_dir/'instrument-sans-latin.woff2').read_bytes()).decode('ascii')
 font_license = (font_dir/'instrument-sans-OFL.txt').read_text()
 font_css = f"""
@font-face {{
  font-family: "Instrument Sans";
  src: url(data:font/woff2;base64,{font}) format("woff2");
  font-style: normal;
  font-weight: 400 700;
  font-display: swap;
}}
"""
 css=font_css+(ROOT/'frontend/styles.css').read_text()+(ROOT/'frontend/editorial.css').read_text()
 if photos:css+=(ROOT/'frontend/field-photos.css').read_text()
 private_archive_note='The local photo edition contains supplied photographs for private review. No unpublished locations, downloaded unlicensed covers or public photo permissions are asserted.' if photos else 'No unpublished author photographs, downloaded unlicensed covers or private event locations.'
 private_notice='<aside class="private-notice">PHOTO EDITION / PRIVATE PREVIEW <span>Supplied photographs and reference images; dates, credits and public reuse rights await confirmation.</span></aside>' if photos else ''
 out=[f'''<!doctype html>
<html lang="en">
<head>
 <meta charset="utf-8">
 <meta name="viewport" content="width=device-width, initial-scale=1">
 <meta name="description" content="An independent cultural exploration of California electronic music, records, people and scenes.">
 <title>Pacific Frequencies | California’s electronic soul</title>
 <style>{css}</style>
</head>
<body>
 <a class="skip" href="#main">Skip to content</a>
 <header class="magazine-header" id="top">
  <div class="mast">
   <div class="masthead">
    <h1>Pacific Frequencies</h1>
    <p>A French musician’s exploration of California’s electronic soul.</p>
   </div>
   <nav aria-label="Editorial sections">{nav}</nav>
  </div>
 </header>
 <main id="main">{private_notice}
{render_front(d['stories'], sections, local_photos, M, image)}''']
 out.append(render_contents(d['sections'], E))
 j=d['journey'];out.append(f'<section id="journey" class="journey"><p class="kicker">Listening journey</p><h2>{text(j["title"])}</h2><p class="journey-intro">{text(j["intro"])}</p><div class="steps">')
 for i,step in enumerate(j['steps'],1):
  e=E[step['id']];links=' · '.join(src(s,'Listen / source ↗' if len(e['links'])==1 else S[s]['title']) for s in e['links'])
  out.append(f'<article class="step"><div class="index">{i:02} · {text(step["lens"])}</div><h3>{a("#"+e["id"],e["name"])}</h3><div class="small">{text(e["era"])} · {text(e["region"])}</div><p>{text(step["note"])}</p><div class="linkrow">{links}</div></article>')
 out.append('</div></section>')
 out.append('<section id="watch" class="section"><div class="sectionhead"><h2>Watch</h2><p>Documentaries, music videos and a synthesizer shop tour. Watch at the original publisher.</p></div><div class="watch-grid">')
 for m in d['media']:
  if m['display']=='video':out.append(f'<div id="media-{m["id"]}">'+media_view(m)+'</div>')
 out.append('</div></section>')
 out.append('<section id="reading-room" class="section"><div class="sectionhead"><h2>Reading Room</h2><p>A curated route into the culture. Start with firsthand interviews, then follow records, films and archives. Every link opens the original source; the notes explain why it matters.</p></div>')
 for group in d['reading_room']:
  out.append(f'<div class="reading-group"><h3>{text(group["title"])}</h3><div class="reading-grid">')
  for item in group['items']:
   source=S[item['source_id']]
   out.append(f'<article class="reading-item"><div class="kicker">{text(item["format"])} · {text(item["label"])}</div><h4>{src(item["source_id"],source["title"]+" ↗")}</h4><div class="meta">{text(source["publisher"])}</div><p>{text(item["why"])}</p></article>')
  out.append('</div></div>')
 out.append('</section>')
 out.append(render_articles(d['stories'], sections, E, S, local_photos, remaining_photos, M, image))
 out.append('<div class="filter" hidden id="filters"><label for="q">Find an entry</label><input type="search" id="q" placeholder="Artist, shop, location, record…"><label for="filter-section">Section</label><select id="filter-section"><option value="">All</option>'+''.join(f'<option value="{s["id"]}">{s["title"]}</option>' for s in d['sections'])+'</select><button id="reset" type="button">Clear</button><span class="search-state" id="search-state" aria-live="polite"></span></div>')
 for s in d['sections']:
  out.append(f'<section id="{s["id"]}" class="section editorial"><div class="sectionhead"><h2>{s["title"]}</h2><p>{text(s["intro"])}</p></div>')
  if remaining_photos:out.append(render_reference_stories(remaining_photos,s['id'])+render_gallery(remaining_photos,s['id']))
  if s['id']=='sound-lab':out.append('<div class="feature">'+notes_md('content/sound-lab.md')+'</div>')
  if s['id']=='field-notes':out.append('<div class="feature">'+notes_md('content/field-notes.md')+'</div>')
  out.append('<div class="entries">'+''.join(card(e) for e in d['entities'] if e['section']==s['id'])+'</div></section>')
 out.append('<section class="section" id="visual-library"><div class="sectionhead"><h2>Media library</h2><p>Original release artwork, event flyers, interviews and storefront photography are linked to their publishers when redistribution rights are unknown. Only licensed images are displayed directly.</p></div><div class="watch-grid">')
 for m in d['media']:
  if m['display']!='video':out.append(f'<div id="media-{m["id"]}">'+media_view(m)+'</div>')
 out.append('</div></section>')
 out.append(f'<section class="archive" id="archive"><h2>Open archive</h2><p>Initial research checked against source pages on 28 December 2026. The following source directory and intake backlog preserve research leads without silently promoting them to facts.</p><details open><summary>Source directory ({len(S)})</summary><ol class="source-list">'+''.join(f'<li>{src(s["id"])}<br><span class="meta">{text(s["publisher"])} · {text(s["kind"])}</span></li>' for s in S.values())+'</ol></details>')
 out.append(f'<details><summary>Original research intake ({len(d["backlog"])} leads, including partial research)</summary><ul>'+''.join(f'<li>{a("#"+r["entity_id"],r["name"]) if "entity_id" in r else text(r["name"])} <span class="meta">· {text(r["category"])} · {text(r["status"].replace("_"," "))}</span></li>' for r in d['backlog'])+'</ul></details><p class="small">{private_archive_note} External media depends on publisher availability. Source-page review does not certify playback, rights beyond the stated license, or attendance at listed events.</p></section></main><footer class="foot"><p>Pacific Frequencies · An independent publication by Harold Al Souk</p><div class="small">Editorial references: '+a('https://www.durevie.paris/','Dure Vie')+' · '+a('https://trommelmusic.com/','Trommel')+' · '+a('https://ra.co/','Resident Advisor')+'</div></footer>')
 js=(ROOT/'frontend/main.js').read_text()
 out.append(f'<script>{js}</script><!--\n{font_license}--></body></html>')
 output.parent.mkdir(parents=True,exist_ok=True);output.write_text(''.join(out),encoding='utf-8');print(f'Built {output}')
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--with-field-photos',action='store_true',help='Build a local private photo edition; not for public deployment')
 parser.add_argument('--output',type=Path,help='Optional output path')
 args=parser.parse_args()
 output=args.output or (ROOT/'private/preview/index.html' if args.with_field_photos else ROOT/'site/index.html')
 build(output,args.with_field_photos)
