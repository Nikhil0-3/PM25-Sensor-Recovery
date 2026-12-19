import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from models import *
from features import *
from forecast import base
import joblib
class Design(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=load(W/'data.npz')
        cls.t=np.where(cls.d['block']==3)[0][:7]
        cls.c,cls.g=actions(cls.d,cls.t,151)
    def test_audit(self):
        self.assertEqual([int((self.d['block']==j).sum()) for j in range(6)],C['origins'])
        self.assertEqual(len(self.d['extra']),1996)
        self.assertEqual(int(np.isnan(self.d['y']).sum()),8739)
        for j in range(6):
            t=np.where(self.d['block']==j)[0]
            self.assertTrue((t>=self.d['cuts'][j]).all() and (t+1<self.d['cuts'][j+1]).all())
    def test_single_reveal(self):
        x=history(self.d,self.t,self.g)
        a=self.c[:,0]
        x1=reveal(x,self.d,self.t,a)
        self.assertTrue(np.isnan(pick(x[:,:,0],self.c)).all())
        np.testing.assert_array_equal(x[:,:,1:],x1[:,:,1:])
        self.assertTrue((np.isfinite(x1[:,:,0]).sum(1)==10).all())
        np.testing.assert_equal(x1[np.arange(len(x)),a,0],self.d['y'][self.t,a])
    def test_features(self):
        x=history(self.d,self.t,self.g)
        v=local(x,self.d['cal'][self.t])
        for b in range(len(v)):
            for j in range(12):
                u=x[b,j]
                o=np.where(np.isfinite(u))[0]
                self.assertEqual(v[b,j,AGE],o[0] if len(o) else 25)
                peers=np.delete(x[b,:,0],j).astype(float)
                np.testing.assert_allclose(v[b,j,29:32],[np.nanmean(peers),np.nanstd(peers),np.isfinite(peers).sum()],rtol=1e-5,atol=1e-5)
    def test_mask_future(self):
        d=self.d
        for ti in self.t[:2]:
            t=np.array([ti]);c,g=actions(d,t,151)
            altered=dict(d,y=d['y'].copy())
            altered['y'][ti+1:]=44444
            altered['y'][ti,c[0]]=54321
            for v,w in zip(correlations(d,3),correlations(altered,3)):np.testing.assert_equal(v,w)
            # A masked earlier lag can belong to the already frozen training window.
            # Varying such a lag tests the input transformation, not a refit.
            for j in c[0]:altered['y'][ti-g[0,j]+1:ti+1,j]=54321
            a=history(d,t,g)
            b=history(altered,t,g)
            np.testing.assert_equal(a,b)
            np.testing.assert_equal(local(a,d['cal'][t]),local(b,d['cal'][t]))
    def test_center(self):
        a=load(W/'forward1_151.npz')
        z=target(a,'proposed')
        np.testing.assert_allclose(z.mean(1),0,atol=0.0001)
        diff=z.mean(2)
        np.testing.assert_allclose(diff-diff[:,:1],a['loss'][:,:1]-a['loss'],atol=0.00002)
    def test_ties(self):
        self.assertTrue((np.diff(self.c,axis=1)>0).all())
        self.assertTrue((np.sort(pick(self.g,self.c),axis=1)==C['ages']).all())
    def test_analytic_derivatives(self):
        rng=np.random.default_rng(100)
        for graph,dim in [(False,3),(False,2),(True,2)]:
            c=np.array([[0,4,8],[1,3,5]])
            x=rng.normal(size=(2,12,5) if graph else (72 if dim==3 else 6,5))
            adj=rng.random((12,12))/12
            t=rng.normal(size=(2,3,12) if dim==3 else (2,3))
            p=[v.astype(float) for v in init(rng,5,8,graph)]
            def cost():
                if graph:
                    y,cache=graphnet(p,x,c,adj)
                    return np.mean((y-t)**2)-np.sum(softmax(t)*np.log(softmax(y)))/len(t)
                y,cache=dense(p,x)
                e=y.reshape(t.shape)-t
                return (np.mean(e.mean(2)**2)+0.3*np.mean(e**2)) if dim==3 else np.mean(e**2)
            y,cache=graphnet(p,x,c,adj) if graph else dense(p,x)
            dy=derivative(y,t,0.3,graph)
            g=graphback(p,cache,dy,adj) if graph else denseback(p,cache,dy)
            for a,b in zip(p,g):
                delta=rng.normal(size=a.shape)
                eps=1.e-6
                a+=eps*delta; high=cost()
                a-=2*eps*delta; low=cost()
                a+=eps*delta
                self.assertAlmostEqual((high-low)/(2*eps),(b*delta).sum(),places=5)
if __name__=='__main__':unittest.main()
