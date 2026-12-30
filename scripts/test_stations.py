import datetime as dt
import unittest
from stations import choose,due
from taste import select,profile
from listening import update,evaluate
from insights import connect,snapshot,report,policy,verified,feedback
from discovery_policy import rerank

class Stations(unittest.TestCase):
    day=dt.date(2026,1,1)
    def setUp(self):
        self.rows=[dict(id=str(i),isrc=str(i),artist=str(i),genre='Pop',title='song',
                        language='中文' if i%3 else '外语',sung='zh' if i%3 else 'en',
                        drive_fit=True,playable=True,trend_rank=i+1,preference_points=2,
                        hot_rank=i+1 if i<12 else 0) for i in range(42)]

    def test_calendar(self):
        for i in range(13):
            d=self.day+dt.timedelta(days=i)
            self.assertEqual(due('gym',d,self.day),i%4==0)
            self.assertEqual(due('study',d),d.weekday()<5)
            self.assertEqual(due('drive',d),d.weekday()==0)

    def test_mix(self):
        for mode in ['weekly']:
            r=choose(mode,self.rows)
            self.assertTrue(r['ready'])
            self.assertGreaterEqual(min(r['languages'].values()),9)
        p=select({'中文':{},'外语':{}},self.rows,set(),set())
        self.assertEqual(len(p),20)
        self.assertGreaterEqual(sum(x['sung']=='en' for x in p),9)
        self.assertEqual(sum(x['source']=='热门' for x in p),6)
        self.assertFalse(choose('study',self.rows)['ready'])
        self.assertFalse(choose('night',self.rows)['ready'])

    def test_recovery(self):
        events=[dict(kind=k,artist='a',date=str(self.day),title='t',consecutive=True)
                for k in ['skip','skip','skip','search','like']]
        m=update({},events,{},dt.datetime(2026,1,1))
        self.assertEqual(m['behavior']['a'],70)
        events.insert(0,dict(kind='dislike',artist='a',date=str(self.day)))
        self.assertIsNone(evaluate(dict(self.rows[0],artist='a'),update({},events,{},dt.datetime(2026,1,1))))

    def test_style(self):
        tracks={'中文':{i:{'Artist':'a','Name':str(i),'Genre':g,'Play Count':n} for i,(g,n) in enumerate([('Pop',1),('Soul',9)])}}
        m=update(tracks,[],{},dt.datetime.now())
        m['genres']={}
        c=dict(self.rows[0],artist='a')
        self.assertGreater(evaluate(dict(c,genre='Soul'),m),evaluate(c,m))

    def test_experiment(self):
        rows=[dict(x,score=3) for x in self.rows]
        rows[0]['similar']=['a']
        r=rerank(rows,{'a':2},{'Pop':3},{'slots':4},self.day)
        self.assertEqual({x['arm'] for x in r[:2]},{'A','B'})
        self.assertNotEqual(r[0]['arm'],rerank(rows,{'a':2},{'Pop':3},{},self.day+dt.timedelta(days=1))[0]['arm'])

    def test_report(self):
        with connect(':memory:') as db:
            for day,n in [('2025-12-31',10),('2026-01-01',60),('2026-01-02',63)]:
                snapshot(db,{'中文':{'a':{'Artist':'Example','Play Count':n}}},day)
            self.assertIn('Example · 3 次',report(db,2026))
            rows=[dict(c,platforms=['x','y'],strategy='hot',novel=True) for c in self.rows[:12]]
            with self.assertRaises(ValueError): verified(db,str(self.day),'daily',rows,[])
            for _ in range(2):
                verified(db,str(self.day),'daily',rows,[c['isrc'] for c in rows])
                feedback(db,[dict(isrc=str(i),kind='like',date=str(self.day)) for i in range(10)])
            result=policy(db,self.day)
            self.assertEqual(result['slots'],6)
            self.assertEqual(result['stats']['platform/x'],dict(shown=12,observed=10,likes=10,rate=1))

    def test_drive(self):
        from drive import plan
        pool=[dict(x,durationInMillis=600000) for x in self.rows]
        old=[dict(pool[0],progress='partial'),dict(pool[1],progress='complete'),pool[2]]
        result=plan(old,pool,[pool[3]]*4)
        self.assertTrue(result['ready'])
        self.assertEqual(result['minutes'],180)
        self.assertEqual([x['id'] for x in result['kept']],['0','2'])
        ids={x['id'] for x in result['add']}
        self.assertEqual(len(ids),16)
        self.assertFalse(ids.intersection({'0','1','2','3'}))
        self.assertFalse(plan(old,[],[])['ready'])
