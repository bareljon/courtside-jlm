import copy,json,unittest
from pathlib import Path
from engine import build,DataError,payload
F=json.loads((Path(__file__).parent/'public_fixture.json').read_text(encoding='utf-8'))
class EngineTests(unittest.TestCase):
    def build(self,g=None,t=None):
        return build(F['games'] if g is None else g,F['standings'] if t is None else t,F['captured_at'],'test')
    def test_counts(self):
        d=self.build(); self.assertEqual(d['counts'],{'played':19,'technical':12,'pending':12,'overdue':2});self.assertEqual(len(d['teams']),10)
    def test_mfa(self):
        s=next(t for t in self.build()['teams'] if t['name']=='משרד החוץ')['professional']; self.assertEqual((s['played'],s['wins'],s['technical_wins'],s['avg_for'],s['avg_against'],s['avg_difference']),(5,4,2,30,19.8,10.2))
    def test_no_real_games(self):
        s=next(t for t in self.build()['teams'] if t['name']=='לביא רכבת הקלה')['professional']; self.assertEqual(s['played'],0);self.assertIsNone(s['avg_for']);self.assertIsNone(s['elo']);self.assertEqual(s['technical_losses'],9)
    def test_missing_fixture(self):
        with self.assertRaises(DataError): self.build(g=F['games'][:-1])
    def test_duplicate(self):
        with self.assertRaises(DataError): self.build(g=F['games']+[F['games'][0]])
    def test_mismatch(self):
        t=copy.deepcopy(F['standings']);t[0][-1]='99'
        with self.assertRaises(DataError): self.build(t=t)
    def test_partial_score(self):
        g=copy.deepcopy(F['games']);r=next(x for x in g if x[7] is not None);r[8]=None
        with self.assertRaises(DataError): self.build(g=g)
    def test_ambiguous_tie(self):
        g=copy.deepcopy(F['games']);r=next(x for x in g if x[7] is not None);r[7]=r[8]='0'
        with self.assertRaises(DataError): self.build(g=g)
    def test_payload(self):
        p=payload(1,'fresh',40,3); self.assertEqual((p['start'],p['length'],p['draw'],p['wdtNonce']),('40','20','3','fresh'))
if __name__=='__main__':unittest.main()
