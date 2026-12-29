"""Local overlay checks; public CI never requires private photo files."""
import tempfile, unittest, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_site import build
from field_photos import load_field_photos

class PhotoPreview(unittest.TestCase):
    def test_public_build_excludes_private_photos(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'index.html';build(path)
            html="".join(page.read_text() for page in path.parent.glob("*.html"))
            self.assertNotIn('data:image/webp;base64,',html)
            self.assertNotIn('PHOTO EDITION / PRIVATE PREVIEW',html)
            self.assertNotIn('original_sha256',html)

    @unittest.skipUnless((ROOT/'private/field-photos.json').exists(),'Private review assets not available in public CI')
    def test_private_manifest_and_preview(self):
        photos=load_field_photos()
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'index.html';build(path,field_photos=True)
            html="".join(page.read_text() for page in path.parent.glob("*.html"))
            self.assertEqual(html.count('data:image/webp;base64,'),len(photos))
            for row in photos:
                self.assertNotIn(row['original_filename'],html)
                self.assertNotIn(row['original_sha256'],html)
            self.assertIn('PHOTO EDITION / PRIVATE PREVIEW',html)
            self.assertIn('class="photo-tags"',html)
            self.assertIn('archive.html#agora">Agora Records</a>',html)

    @unittest.skipUnless((ROOT/'private/field-photos.json').exists(),'Private review assets not available in public CI')
    def test_private_preview_cannot_replace_public_build(self):
        with self.assertRaises(ValueError):
            build(ROOT/'site/index.html',field_photos=True)
