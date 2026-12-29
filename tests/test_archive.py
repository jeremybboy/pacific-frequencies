import copy,sys,unittest,tempfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from validate_content import load,validate
from build_site import build
from editorial import EDITORS_LETTER_PAGE
class Page(HTMLParser):
 def __init__(self):super().__init__();self.ids=[];self.hrefs=[];self.img=[];self.h1=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.append(a['id'])
  if tag=='a':self.hrefs.append(a.get('href',''))
  if tag=='img':self.img.append(a)
  if tag=='h1':self.h1+=1
class TestArchive(unittest.TestCase):
 def test_valid_archive(self):self.assertEqual(validate(load()),[])
 def test_negative_missing_source(self):
  d=load();d['entities'][0]['sources']=['missing'];self.assertTrue(validate(d))
 def test_negative_unknown_target(self):
  d=load();d['relationships'][0]['to_id']='missing';self.assertTrue(validate(d))
 def test_negative_unknown_image_rights(self):
  data=load()
  photo=next(row for row in data['media'] if row['id']=='skyline-image')
  photo.update(display='remote_image',rights='unknown')
  self.assertTrue(any('image rights or URL missing' in error for error in validate(data)))
 def test_duplicate_id(self):
  d=load();d['entities'].append(copy.deepcopy(d['entities'][0]));self.assertTrue(validate(d))
 def test_reading_room(self):
  d=load();self.assertGreaterEqual(sum(len(g['items']) for g in d['reading_room']),60)
  d['reading_room'][0]['items'][0]['source_id']='not-a-real-source';self.assertTrue(validate(d))
  d=load();d['reading_room'][0]['items'][0]['contexts']=['unknown-subject']
  self.assertTrue(any('known artist, place or archive section' in message for message in validate(d)))
 def test_editorial_story_requires_public_image_and_known_evidence(self):
  data=load()
  data['stories'][0]['image']='ssla-documentary'
  data['stories'][0]['body'][0]['sources']=['unknown-editorial-source']
  errors=validate(data)
  self.assertTrue(any('credited public photo' in error for error in errors))
  self.assertTrue(any('unknown source' in error for error in errors))
 def test_html(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t)
   build(root/'index.html')
   html={path.name:path.read_text() for path in root.glob('*.html')}
   pages={}
   for name,body in html.items():
    page=Page()
    page.feed(body)
    pages[name]=page
    self.assertEqual(len(page.ids),len(set(page.ids)),name)
    self.assertEqual(page.h1,1,name)
    self.assertTrue(all(image.get('alt') for image in page.img),name)
    self.assertNotIn('src="https://www.youtube',body)
    self.assertNotIn('src="https://upload.wikimedia.org/wikipedia/commons/e/e8/Syd',body)
   for name,page in pages.items():
    for url in page.hrefs:
     route=urlsplit(url)
     if not route.scheme:
      target=route.path or name
      self.assertTrue(target in pages or (root/target).is_file(),(name,url))
      if route.fragment:
       self.assertIn(route.fragment,pages[target].ids,(name,url))
    for image in page.img:
     path=urlsplit(image['src'])
     if not path.scheme:
      self.assertTrue((root/path.path).is_file(),image['src'])
   self.assertIn('listen.html#compare-scenes',pages[EDITORS_LETTER_PAGE].hrefs)
   self.assertIn('compare-scenes',pages['listen.html'].ids)
   self.assertIn(EDITORS_LETTER_PAGE,pages['index.html'].hrefs)
   self.assertNotIn('A French musician’s exploration',html['index.html'])
   data=load()
   history_page='story-'+data['homepage']['event_history']+'.html'
   self.assertTrue({'vinyl-shops.html','synth-shops.html','collectives.html','venues.html',
                    'artists.html','listen.html',history_page}.issubset(pages['index.html'].hrefs))
   for name in ('venues.html','collectives.html'):
    self.assertIn(history_page,pages[name].hrefs)
   self.assertIn(history_page,pages['story-how-melt-builds-a-room.html'].hrefs)
   self.assertIn('moontribe',pages['collectives.html'].ids)
   self.assertIn('desert-hearts',pages['venues.html'].ids)
   self.assertIn('chapter-one-records',pages['vinyl-shops.html'].ids)
   self.assertIn('future-music',pages['synth-shops.html'].ids)
   self.assertIn('production-notes',pages['listen.html'].ids)
   for entity in ('adam-rose','hank','lubelski'):
    self.assertIn(f'artists.html#{entity}',pages['index.html'].hrefs)
   photos={photo['id']:photo['file'] for photo in data['public_photos']}
   expected=['photos/'+photos[paragraph['photo']] for section in data['editors_letter']['sections']
             for paragraph in section['paragraphs'] if 'photo' in paragraph]
   self.assertEqual([image['src'] for image in pages[EDITORS_LETTER_PAGE].img],expected)
   self.assertIn('story-los-angeles-on-record.html',pages[EDITORS_LETTER_PAGE].hrefs)
   self.assertIn('archive.html',pages['index.html'].hrefs)
   gallery_photos=[image.get('src') for image in pages['photos.html'].img]
   self.assertEqual(set(gallery_photos),{'photos/'+photo['file'] for photo in load()['public_photos']})
   self.assertEqual(len(gallery_photos),len(set(gallery_photos)))
   self.assertTrue(all(not urlsplit(image['src']).netloc for page in pages.values() for image in page.img))
   self.assertNotIn('reading-room',pages['index.html'].ids)
   self.assertNotIn('filters',pages['index.html'].ids)
   self.assertIn('Future Music',html['archive.html'])
   self.assertIn('Perfect Circuit',html['archive.html'])
   sources={source['id']:source['url'] for source in data['sources']}
   entities={entity['id']:entity for entity in data['entities']}
   for artist in data['homepage']['artists']:
    entity=entities[artist['entity']]
    self.assertIn(sources[entity['profile']['source']],pages['index.html'].hrefs)
   for entity in entities.values():
    if entity['type']=='artist':
     self.assertIn(sources[entity['profile']['source']],pages['archive.html'].hrefs)
     self.assertIn(entity['id'],pages['artists.html'].ids)
   self.assertTrue({'photos.html','listen.html'}.issubset(pages['archive.html'].hrefs))
   for group in data['reading_room']:
    for item in group['items']:
     self.assertIn(sources[item['source_id']],pages['archive.html'].hrefs)
   self.assertIn('photos/maestropolis-volume-five.webp',html['listen.html'])
   self.assertIn('https://maestropolisrecords.bandcamp.com/album/maestropolis-various-artists-vol-5',html['listen.html'])
   for story in load()['stories']:
    self.assertIn(f'story-{story["id"]}',pages[f'story-{story["id"]}.html'].ids)
if __name__=='__main__':unittest.main()
