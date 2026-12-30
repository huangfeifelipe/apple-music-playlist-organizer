import datetime as dt
import unittest
from listening import update, evaluate
from taste import select, profile, recording

class Listening(unittest.TestCase):
    def setUp(self):
        self.now=dt.datetime(2026,5,10)
        self.groups={'中文':{i:{'Artist':'A','Name':str(i),'Genre':'Pop','Play Count':5,
                    'Play Date UTC':self.now-dt.timedelta(days=i)} for i in (1,2,3,100)},'外语':{}}
        self.pool=[dict(id=str(i),artist=str(i),language='中文',title=str(i),genre='Pop',
                        hot_rank=i+1 if i<8 else 0) for i in range(30)]
    def test_memory(self):
        m=update(self.groups,[],{},self.now)
        self.assertEqual(m['ask'],['a'])
        self.assertEqual(len(m['old']),1)
        events=[dict(kind=k,date='2026-05-10',artist='A') for k in ['search','asked','dislike']]
        m=update(self.groups,events,m,self.now)
        self.assertFalse(m['ask'])
        self.assertEqual(len(m['searches']),1)
        self.assertIsNone(evaluate(dict(self.pool[0],aliases=['A']),m))
    def test_revisit(self):
        c=dict(self.pool[-1],artist='A',title='100',revisit=True)
        picks=select(profile(self.groups,self.now),[c]+self.pool,{recording(c)},set())
        self.assertEqual(len(picks),20)
        self.assertEqual(sum(bool(x.get('revisit')) for x in picks),1)
        self.assertEqual(sum(x['source']=='热门' for x in picks),6)
    def test_skip(self):
        e=dict(kind='skip',date='2026-05-10',artist='0',title='0',start=5,end=20)
        m=update(self.groups,[e],{},self.now)
        self.assertIsNone(evaluate(self.pool[0],m))
        self.assertIsNotNone(evaluate(dict(self.pool[0],title='other'),m))
        self.assertIsNotNone(evaluate(self.pool[0],update(self.groups,[e],m,self.now+dt.timedelta(days=15))))

    def test_behavior_points(self):
        events=[dict(kind=k,date='2026-05-10',artist=a,event_id=a)
                for k,a in [('like','F'),('search','S'),('complete','P')]]
        events.extend([events[0],dict(kind='search',date='2026-05-10',artist='X',automatic=True)])
        m=update(self.groups,events,{},self.now)
        self.assertEqual(m['behavior'],{'f':50,'s':20,'p':30})
        self.assertEqual(len(m['searches']),1)
        scores=[evaluate(dict(self.pool[0],artist=a),m) for a in ['F','S','P','X']]
        for score,expected in zip(scores,[50,20,30,0]):
            self.assertAlmostEqual(score-scores[-1],expected)
        self.assertEqual(update(self.groups,events,m,self.now+dt.timedelta(days=7))['behavior'],
                         {'f':25,'s':10,'p':15})
        self.assertFalse(update(self.groups,[],{},self.now)['behavior'])

    def test_additive_feedback(self):
        def e(kind,**kw):
            return dict(kind=kind,artist='A',title='One',date='2026-05-10',**kw)
        events=[e(k) for k in ('like','search','complete','complete')]
        events+=[e('unlike',automatic=True),e('unlike'),e('skip',played_seconds=9),
                 e('skip',played_seconds=110,duration_seconds=220,consecutive=True),
                 e('skip',consecutive=True)]
        m=update({},events,{},self.now)
        self.assertEqual(m['behavior']['a'],80)
        self.assertEqual(m['song_points']['a']['one'],-80)
        self.assertEqual(evaluate(dict(self.pool[0],artist='alias',aliases=['A','a']),m),80)
        self.assertEqual(update({},events[:4],{},self.now)['behavior']['a'],130)
        events.insert(-1,e('complete'))
        self.assertEqual(update({},events,{},self.now)['behavior']['a'],160)

    def test_dislike_and_unknown_skip(self):
        def e(kind): return dict(kind=kind,date='2026-05-10',artist='0',title='0')
        m=update({},[e('dislike')],{},self.now)
        self.assertEqual(m['song_points']['0']['0'],-100)
        self.assertIsNone(evaluate(self.pool[0],m))
        self.assertEqual(evaluate(self.pool[0],update({},[e('dislike'),e('undo')],{},self.now)),0)
        self.assertFalse(update({},[e('skip')]*3,{},self.now)['behavior'])
        self.assertEqual(evaluate(self.pool[0],update({},[e('unlike')],{},self.now)),-40)

    def test_scores_change_both_rankings(self):
        from explore import discover
        from listening import enrich
        import json, tempfile
        events=[dict(kind='search',artist='2',date='2026-05-10'),
                dict(kind='unlike',artist='1',title='1',date='2026-05-10'),
                dict(kind='unlike',artist='0',title='0',date='2026-05-10',automatic=True)]
        m=update(self.groups,events,{},self.now)
        with tempfile.NamedTemporaryFile('w') as f:
            json.dump(m,f)
            f.flush()
            pool=enrich([dict(c,isrc=c['id']) for c in self.pool[:3]],f.name)
        self.assertEqual([c['preference_points'] for c in pool],[16,-24,36])  # +1 matching language
        self.assertEqual(pool[2]['preference_points']-pool[0]['preference_points'],20)
        picks=select(profile(self.groups,self.now),pool,set(),set(),hot=2)
        self.assertEqual([c['id'] for c in picks],['2','0'])
        tracks=list(self.groups['中文'].values())
        self.assertEqual(discover(tracks,pool,[],[],self.now)[0]['id'],'2')
