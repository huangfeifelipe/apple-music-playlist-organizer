import unittest, datetime
from explore import discover

class Discovery(unittest.TestCase):
    def test_signals(self):
        a=dict(id='1',artist='A',title='One',genre='Pop',isrc='a')
        b=dict(a,id='2',artist='B',isrc='b',similar=['C'],traits=['soft'])
        def run(tracks=[],events=[],history=[]):
            return discover(tracks,[a,b,dict(b,id='3',artist='D')],history,events,datetime.datetime.utcnow())
        self.assertEqual(run(),[])
        for kind in ('search','follow','share'):
            self.assertEqual(run(events=[dict(kind=kind,artist='C')])[0]['id'],'2')
        self.assertEqual(run(events=[dict(kind='share',traits=['soft'])])[0]['id'],'2')
        self.assertEqual(len(run([dict(Artist='C',Genre='Pop',Name='X',**{'Play Count':8})],history=[a])),1)
        self.assertEqual(run([dict(Artist='A',Name='One')])[0]['id'],'1')
        self.assertFalse(run([dict(Artist='A',Name='One')],history=[a]))
