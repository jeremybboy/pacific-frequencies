"""Offline semantic validation of the canonical archive."""
import json,re
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
TYPES={'artist','label','release','track','musical tradition','venue','record shop','instrument shop','studio / museum','collective','event','festival','place','production technique','instrument','interview','documentary','photograph','flyer','editorial article','personal field note'}
REL={'created','associated_with','used_instrument','member_of','released_on','founded_by_artist','remixed','co_founded','influenced_by','organizes','collaborated_with','billed_at','recorded_at','performed_at','organized_by','sampled','historical_lineage','aesthetic_similarity'}
def read(path):return json.loads((ROOT/path).read_text())
def validate(data):
 errors=[]
 def check(ok,msg):
  if not ok: errors.append(msg)
 def index(rows,name):
  ids={}
  for r in rows:
   i=r.get('id','');check(bool(re.fullmatch(r'[a-z0-9-]+',i)),f'{name}: invalid ID {i}');check(i not in ids,f'{name}: duplicate {i}');ids[i]=r
  return ids
 es=index(data['entities'],'entities');ss=index(data['sources'],'sources');ms=index(data['media'],'media')
 sec=index(data['sections'],'sections')
 check(len(sec)==6,'Exactly six editorial sections required')
 for section in sec.values():
  if 'featured_entity' in section:
   pick=es.get(section['featured_entity'],{})
   check(pick.get('section')==section['id'],f'{section["id"]}: featured entry must belong to this section')
 for s in ss.values():
  check(all(s.get(k) for k in ('title','publisher','url','kind','last_verified','verification')),f'{s["id"]}: missing source metadata')
  check(urlsplit(s['url']).scheme=='https' and bool(urlsplit(s['url']).netloc),f'{s["id"]}: invalid URL')
 for e in es.values():
  check(e.get('type') in TYPES,f'{e["id"]}: invalid type');check(e.get('section') in sec,f'{e["id"]}: invalid section')
  check(all(e.get(k) for k in ('name','region','era','summary','sources','last_verified')),f'{e["id"]}: missing content')
  if e.get('type')=='artist':
   check('profile' in e,f'{e["id"]}: artist needs a public profile or listening link')
  if 'profile' in e:
   profile=e['profile']
   check(e['type']=='artist' and bool(profile.get('platform')) and profile.get('source') in ss
         and profile['source'] in e['sources'],
         f'{e["id"]}: invalid artist profile link')
  if 'field_note' in e:
   check(e['type']=='artist' and bool(e['field_note'].strip()),f'{e["id"]}: invalid artist field note')
  check(e['status']=='source_checked',f'{e["id"]}: not source checked')
  for s in e['sources']+e['links']:check(s in ss,f'{e["id"]}: unknown source {s}')
  for m in e['media']:check(m in ms,f'{e["id"]}: unknown media {m}')
 seen=set()
 for r in data['relationships']:
  k=(r['from_id'],r['to_id'],r['type']);check(k not in seen,f'duplicate relationship {k}');seen.add(k)
  check(r['from_id'] in es and r['to_id'] in es,f'invalid relationship {k}');check(r['type'] in REL,f'unknown relation {k}')
  check(bool(r['sources']) and all(s in ss for s in r['sources']),f'uncited relationship {k}')
  check(r['status'] in {'documented','interpretation','hypothesis'},f'unknown evidence status {k}')
 for m in ms.values():
  check(all(m.get(k) for k in ('title','kind','source_id','creator','rights','caption','alt','last_verified','asset_status')),f'{m["id"]}: missing media metadata')
  check(m['source_id'] in ss,f'{m["id"]}: unknown media source');check(all(e in es for e in m['related']),f'{m["id"]}: unknown related entity')
  if m['display']=='remote_image':check(bool(m.get('license_url')) and m['rights'] in {'Public domain','CC BY 2.0','CC BY-SA 4.0'} and urlsplit(m.get('url','')).scheme=='https',f'{m["id"]}: image rights or URL missing')
  elif m['display']=='video':check(bool(re.fullmatch(r'[A-Za-z0-9_-]{11}',m.get('youtube_id',''))),f'{m["id"]}: invalid video ID')
  else:check(m['display']=='link',f'{m["id"]}: unsupported display')
  if m.get('preview_url'):
   preview=urlsplit(m['preview_url'])
   check(m['display']=='remote_image' and preview.scheme=='https' and bool(preview.netloc),f'{m["id"]}: invalid photo rendition')
 for j in data['journey']['steps']:check(j['id'] in es and bool(j['lens']) and bool(j['note']),f'Invalid listening step {j}')
 check(len(data['journey']['steps'])>=5,'Listening journey must contain at least five records')
 comparison=data['journey'].get('comparison',{})
 check(all(comparison.get(key) for key in ('title','intro','rows')),'Listening comparison is incomplete')
 for row in comparison.get('rows',[]):
  check(all(row.get(key) for key in ('place','style','cue','records')),'Listening comparison row is incomplete')
  for record in row.get('records',[]):
   check(all(record.get(key) for key in ('artist','title')) and record.get('source') in ss,
         'Listening comparison record needs a title, artist and known source')
 for note in data['journey'].get('production_notes',[]):
  check(all(note.get(key) for key in ('title','text','sources')) and all(key in ss for key in note['sources']),
        'Production note needs a title, listening cue and known source')
 seen_reading=set()
 for group in data['reading_room']:
  check(bool(group.get('title')) and bool(group.get('items')),'Reading room group missing title/items')
  for item in group.get('items',[]):
   sid=item.get('source_id');check(sid in ss,f'Reading room: unknown source {sid}')
   check(sid not in seen_reading,f'Reading room: duplicate source {sid}');seen_reading.add(sid)
   check(item.get('format') in {'Read','Watch','Listen','Explore'} and bool(item.get('why')) and bool(item.get('label')),f'Source notes: incomplete annotation {sid}')
   contexts=item.get('contexts',[])
   check(bool(contexts) and len(contexts)==len(set(contexts)) and all(target in es or target in sec for target in contexts),
         f'Source notes: {sid} needs a known artist, place or archive section')
 photos=index(data['public_photos'],'public photos')
 photo_files=set()
 photo_numbers=set()
 for photo_id,photo in photos.items():
  filename=photo.get('file','')
  size=photo.get('dimensions',[])
  check(bool(re.fullmatch(r'[a-z0-9-]+\.webp',filename)) and filename not in photo_files and (ROOT/'frontend/public-photos'/filename).is_file(),f'{photo_id}: invalid public photo file')
  photo_files.add(filename)
  check(photo.get('section') in sec,f'{photo_id}: invalid photo archive section')
  number=photo.get('photo_number')
  if number is None:
   check(bool(photo.get('reference_id')),f'{photo_id}: missing source photo number or reference')
  else:
   check(isinstance(number,int) and number>0 and number not in photo_numbers,f'{photo_id}: invalid or duplicate source photo number')
   photo_numbers.add(number)
  check(photo.get('caption_basis') in {'supplied_context','visual_description'},f'{photo_id}: invalid caption basis')
  check(len(size)==2 and all(isinstance(value,int) and value>0 for value in size) and all(photo.get(k) for k in ('title','caption','alt')),f'{photo_id}: incomplete public photo metadata')
  for tag in photo.get('tags',[]):
   check(bool(tag.get('label')) and ('entity' not in tag or tag['entity'] in es),f'{photo_id}: invalid photo tag')
 release=data['journey'].get('featured_release',{})
 if release:
  check(all(release.get(k) for k in ('title','note')) and release.get('source') in ss and release.get('photo') in photos,'Invalid featured vinyl release')
 stories=index(data['stories'],'stories')
 check(bool(stories) and bool(data['stories'][0].get('image')),'A photograph is required for the cover story')
 for story_id,story in stories.items():
  check(story.get('section') in sec and all(story.get(k) for k in ('title','intro','kind','body','related','links')),f'{story_id}: incomplete editorial story')
  primary=[story['image']] if story.get('image') else []
  for image_id in primary+story.get('article_images',[]):
   photo=ms.get(image_id,{})
   dimensions=photo.get('dimensions',[])
   check(image_id in photos or (photo.get('display')=='remote_image' and len(dimensions)==2 and all(isinstance(size,int) and size>0 for size in dimensions)),f'{story_id}: editorial image must be a credited public photo with dimensions')
  for paragraph in story.get('body',[]):
   paragraph_sources=paragraph.get('sources',[])
   check(bool(paragraph.get('text') and paragraph_sources) and all(source in ss for source in paragraph_sources),f'{story_id}: incomplete paragraph or unknown source')
   if paragraph.get('photo'):
    check(paragraph['photo'] in photos,f'{story_id}: unknown in-story photograph')
  for recording in story.get('listening',[]):
   check(recording.get('source') in ss and all(recording.get(key) for key in ('artist','cue')),f'{story_id}: invalid listening cue')
  for item in story.get('links',[]):
   check(item.get('kind') in {'Read','Listen','Watch','Visit'} and item.get('source') in ss,f'{story_id}: invalid editorial link')
  for entity in story.get('related',[]):
   check(entity in es,f'{story_id}: unknown related entry {entity}')
  for related in story.get('related_stories',[]):
   check(related in stories and related!=story_id,f'{story_id}: unknown or self-referencing related story {related}')
 letter=data['editors_letter']
 check(all(letter.get(key) for key in ('title','byline','sections','sources')),'Incomplete editor’s letter')
 for section in letter.get('sections',[]):
  check(bool(section.get('paragraphs')),'Empty editor’s letter section')
  for paragraph in section.get('paragraphs',[]):
   check(bool(paragraph.get('text')),'Empty editor’s letter paragraph')
   if 'photo' in paragraph:
    check(paragraph['photo'] in photos,'Editor’s letter photograph must be a public photo')
 check(all(source in ss for source in letter.get('sources',[])),'Editor’s letter has an unknown source')
 homepage=data['homepage']
 check(homepage.get('cover_photo') in photos,'Homepage cover must be an approved photo')
 for page in ('vinyl-shops','synth-shops'):
  check(all(key in stories for key in homepage.get('shop_stories',{}).get(page,[])), f'{page} has an unknown story')
 history=stories.get(homepage.get('event_history'),{})
 check(history.get('section')=='scenes' and history.get('image') in photos,'Events needs an illustrated history story')
 for feature in homepage.get('featured_artists',[]):
  check(bool(feature.get('note')) and es.get(feature.get('entity'),{}).get('type')=='artist','Invalid featured artist')
 for section in ('shops','events'):
  check(bool(homepage.get(section)),f'Homepage {section} is empty')
  for card in homepage.get(section,[]):
   check(all(card.get(key) for key in ('title','text','category')) and card.get('photo') in photos,
         f'Incomplete homepage {section} card')
   check(all(target in es for target in card.get('related',[])),f'Unknown homepage {section} context')
   targets=('story' in card,'entity' in card)
   check(sum(targets)==1 and (card.get('story') in stories or card.get('entity') in es),f'Invalid homepage {section} link')
 check(bool(homepage.get('atmosphere')) and all(photo in photos for photo in homepage['atmosphere']),'Invalid homepage atmosphere photos')
 names=set()
 for artist in homepage.get('artists',[]):
  name=artist.get('name','').strip().casefold()
  check(bool(name) and name not in names,'Homepage artists require unique names')
  names.add(name)
  check(es.get(artist.get('entity'),{}).get('type')=='artist',f'Invalid homepage artist link: {name}')
 check(bool(names),'Homepage artist list is empty')
 leads=index(data['backlog'],'backlog')
 for row in leads.values():check(row['status'] in {'candidate','partially_researched'} and ('entity_id' not in row or row['entity_id'] in es),f'Invalid backlog row {row["id"]}')
 return errors

def load():return {**{n:read(f'data/{n}.json') for n in ('entities','sources','relationships','media')},'sections':read('content/sections.json'),'journey':read('content/listening-journey.json'),'reading_room':read('content/reading-room.json'),'stories':read('content/stories.json'),'homepage':read('content/homepage.json'),'editors_letter':read('content/editors-letter.json'),'public_photos':read('content/public-photos.json'),'backlog':read('data/research-backlog.json')}
if __name__=='__main__':
 d=load();errors=validate(d)
 if errors:raise SystemExit('\n'.join(errors))
 print('Validated: '+', '.join(f'{len(d[n])} {n}' for n in ('entities','sources','relationships','media','sections','backlog')))
