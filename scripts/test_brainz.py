import uuid
import unittest
from brainz import lookup

class Lookup(unittest.TestCase):
    def test_match(self):
        code='XXAAA1200001'
        rows=[dict(id=str(uuid.UUID(int=1)),length=210000)]
        def get(url):
            if 'musicbrainz.org' in url: return dict(isrc=code,recordings=rows)
            return dict(metadata=dict(audio_properties=dict(length=210)),
                        rhythm=dict(bpm=95),highlevel=dict(mood_sad=dict(value='sad',probability=.55)))
        tags=lookup(code,210000,get)
        self.assertEqual(tags['bpm']['value'],95)
        self.assertNotIn('mood',tags)
        self.assertFalse(lookup(code,190000,get))
        rows.append(rows[0])
        self.assertFalse(lookup(code,210000,get))
