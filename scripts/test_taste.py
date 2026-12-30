import unittest,datetime as dt
from taste import select,weight,profile,recording
class TestTaste(unittest.TestCase):
    def test_weights(self):
        now=dt.datetime.utcnow()
        self.assertEqual(weight({},now),1)
        self.assertGreater(weight({'Play Date UTC':now},now),weight({'Play Date UTC':now-dt.timedelta(days=40)},now))
        self.assertGreater(weight({'Skip Count':100},now),.64)
        self.assertGreater(weight({},now,True),weight({},now))
    def test_picks(self):
        model=profile({'中文':{'1':{'Genre':'Pop','Artist':'甲'}},'外语':{}},dt.datetime.utcnow())
        pool=[dict(id=str(i),title=str(i),artist=str(i//2),genre='Pop',language='中文',hot_rank=i+1 if i<30 else 0) for i in range(60)]
        for n in (0,2,3,6,10,14,20):
            picks=select(model,pool+[pool[0]],{recording(pool[0])},{'1'},n)
            self.assertEqual(len(set(p['id'] for p in picks)),20)
            self.assertEqual(sum(p['source']=='热门' for p in picks),n)
            self.assertFalse({'0','1'} & {p['id'] for p in picks})
            self.assertLessEqual(max(sum(q['artist']==p['artist'] for q in picks) for p in picks),2)
        self.assertEqual(select(model,[],set(),set()),[])
        prior=select(model,pool,set(),set())
        old=prior[:3]+prior[6:13]
        expanded=select(model,pool,set(),set(),prior=old)
        self.assertEqual(expanded[:10],old)
        self.assertEqual(len({c['id'] for c in expanded}),20)
        self.assertEqual(sum(c['source']=='热门' for c in expanded),6)
        self.assertEqual(select(model,pool,set(),set(),prior=expanded),expanded)
    def test_catalog_and_recording_duplicates(self):
        model=profile({'中文':{'1':{'Genre':'Pop','Artist':'甲'}},'外语':{}},dt.datetime.utcnow())
        pool=[dict(id=str(i),artist='甲',title=str(i),language='中文',genre='Pop',isrc='same') for i in range(3)]
        self.assertEqual(len(select(model,pool,set(),set())),1)
        self.assertEqual(len(select(model,pool,set(),set(),20)),0)
