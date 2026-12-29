import copy,sys,unittest,tempfile
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from validate_content import load,validate
from build_site import build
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
  d=load();next(m for m in d['media'] if m['display']=='remote_image')['rights']='unknown';self.assertTrue(validate(d))
 def test_duplicate_id(self):
  d=load();d['entities'].append(copy.deepcopy(d['entities'][0]));self.assertTrue(validate(d))
 def test_reading_room(self):
  d=load();self.assertGreaterEqual(sum(len(g['items']) for g in d['reading_room']),60)
  d['reading_room'][0]['items'][0]['source_id']='not-a-real-source';self.assertTrue(validate(d))
 def test_editorial_story_requires_public_image_and_known_evidence(self):
  data=load()
  data['stories'][0]['image']='ssla-documentary'
  data['stories'][0]['body'][0]['sources']=['unknown-editorial-source']
  errors=validate(data)
  self.assertTrue(any('credited public photo' in error for error in errors))
  self.assertTrue(any('unknown source' in error for error in errors))
 def test_html(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'index.html';build(p);html=p.read_text();page=Page();page.feed(html)
   self.assertEqual(len(page.ids),len(set(page.ids)));self.assertEqual(page.h1,1);self.assertTrue(all(m.get('alt') for m in page.img));self.assertTrue(all(h[1:] in page.ids for h in page.hrefs if h.startswith('#')));self.assertIn('Future Music',html);self.assertIn('Perfect Circuit',html);self.assertIn('id="reading-room"',html);self.assertIn('https://torturetheartist.net/2026/08/30/interview-adam-rose/',html);self.assertNotIn('src="https://www.youtube',html)
   for story in load()['stories']:
    self.assertIn(f'story-{story["id"]}',page.ids)
    self.assertIn(f'#story-{story["id"]}',page.hrefs)
   self.assertLess(page.ids.index('cover'),page.ids.index('featured'))
   self.assertLess(page.ids.index('featured'),page.ids.index('issue-contents'))
   self.assertLess(page.ids.index('issue-contents'),page.ids.index('journey'))
if __name__=='__main__':unittest.main()
