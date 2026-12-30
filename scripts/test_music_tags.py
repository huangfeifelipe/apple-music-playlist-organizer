import unittest
from music_tags import candidate, describe, learn, match, FIELDS

class MusicTags(unittest.TestCase):
    def test_evidence(self):
        self.assertEqual(describe({'Name':'Sad Love','Artist':'A'}),{})
        tags=describe({'Year':1999,'Total Time':90000,'BPM':88},{
            'mood':{'value':'sad'},
            'climax_seconds':dict(value=90,method='manual',source='listener',confidence=1),
            'vocals':dict(value='male',method='estimate',source='guess',confidence=.7)})
        self.assertEqual(set(tags),{'decade','bpm'})
        self.assertEqual(tags['decade']['value'],1990)

    def test_match(self):
        row=dict(genre='Pop',language='中文',releaseDate='2020-01-01',isrc='A',durationInMillis=100000)
        evidence={k:dict(value=v,method='manual',confidence=1,source='listener')
                  for k,v in zip(('mood','bpm','timbre','scene','instruments','vocals','climax_seconds'),
                                 ('calm',87,'warm','study',['piano','bass'],'duet',50))}
        tags=candidate(row,{'isrc:A':evidence})
        self.assertEqual(set(tags),set(FIELDS))
        prefs={}
        learn(prefs,tags,1)
        self.assertEqual(match(prefs,tags),9)
        self.assertEqual(match(prefs,{}),0)
        self.assertNotIn('bpm',candidate(dict(row,isrc='B'),{'isrc:A':evidence}))
