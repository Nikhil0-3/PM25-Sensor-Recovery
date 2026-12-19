import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from inference import *
from evaluate import measured,collect_act
class StatisticalChecks(unittest.TestCase):
    def test_seasons(self):
        m=repeats(7)
        for l,r in [(0,92),(92,184),(184,275),(275,365)]:
            self.assertTrue((m[:,l:r].sum(1)==r-l).all())
        self.assertEqual(len(family),9)
    def test_p(self):
        self.assertAlmostEqual(ptest(np.arange(100),-1),2/101)
        self.assertEqual(ptest(np.arange(100),50),1.)
    def test_uniform(self):
        e=np.arange(1,1+2*5*12).reshape(2,5,12).astype(float)
        e[1,2]=1
        gaps=np.zeros((2,12))
        gaps[:,:3]=1
        r=collect_act(measured(e,gaps),{'learned':np.array([1,1])})
        np.testing.assert_allclose(r['random'][:,0],abs(e[:,1:4]).mean((1,2)))
        np.testing.assert_allclose(r['oracle'][:,2],0.)
        np.testing.assert_allclose(r['learned'][:,0],abs(e[:,2,:]).mean(1))
    def test_calendar(self):
        t=load(W/'data.npz')['cuts'][5]
        dd=np.datetime64('2013-03-01')+np.timedelta64(int(t//24),'D')
        self.assertEqual(str(dd),'2016-03-01')
        self.assertEqual([int((np.datetime64(d)-dd).astype(int)) for d in ('2016-06-01','2016-09-01','2016-12-01','2017-03-01')],[92,184,275,365])
if __name__=='__main__':unittest.main()
