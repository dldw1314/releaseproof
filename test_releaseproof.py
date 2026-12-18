"""Offline tests run the contract code with mocked GenVM storage and HTTP."""
import unittest, json
from types import SimpleNamespace as N
from pathlib import Path

def identity(f):
    return f

class Tests(unittest.TestCase):
    def setUp(self):
        self.r = dict(id=77, draft=False, tag_name='v1', body='Notes', prerelease=False,
                      published_at='2026-01-01T00:00:00Z',
                      assets=[dict(id=1,name='file',size=5,state='uploaded',digest='sha256:abc')])
        self.obj = dict(type='commit',sha='a'*40)
        self.http = 200
        def get(url):
            status = 200
            if '/releases/' in url:
                data, status = self.r, self.http
            elif '/git/ref/' in url:
                data = dict(ref='refs/tags/v1',object=self.obj)
            elif '/git/tags/' in url:
                data = dict(object=dict(type='commit',sha='a'*40))
            else:
                data = dict(full_name='test/repo')
            return N(status=status,body=json.dumps(data).encode())
        gl=N(contract=N(Contract=object),public=N(view=identity,write=identity),
             vm=N(UserError=ValueError),message=N(sender_address='owner'),
             nondet=N(web=N(get=get)),eq_principle=N(strict_eq=lambda f:f()))
        env=dict(gl=gl,TreeMap=dict,u256=int)
        exec(Path('releaseproof.py').read_text().split('from genlayer.storage import TreeMap')[1],env)
        self.c=env['ReleaseProof']()
        for field in self.c.__annotations__:
            setattr(self.c,field,{})
        self.args=['case','test/repo','v1',2000000000,['file'],'a'*40,True]
        self.c.register_release(*self.args)
        self.k='owner:case'

    def check(self, expected, event=None):
        c,k=self.c,self.k
        (c.recheck_release if c.counts[k] else c.verify_release)(k)
        r=json.loads(c.get_report(k))
        self.assertEqual(r['status'],expected)
        self.assertEqual(c.is_verified(k),expected=='VERIFIED')
        if event:self.assertIn(event,r['changes'])
        return r

    def test_restore(self):
        initial=self.check('VERIFIED')
        self.r['assets'][0]['id']=2
        self.check('CHANGED','ASSET_REPLACED:file')
        self.r['assets'][0]['id']=1
        self.assertTrue(self.check('VERIFIED')['since_previous'])
        self.assertEqual(initial,json.loads(self.c.get_history(self.k,1)))

    def test_outage(self):
        self.check('VERIFIED')
        for self.http in (403,429,500):
            self.check('UNAVAILABLE')
        self.http=200
        self.r['assets']=[]
        self.check('CHANGED','ASSET_REMOVED:file')

    def test_tag(self):
        self.obj['type']='tag'
        self.check('VERIFIED')
        self.obj=dict(type='commit',sha='b'*40)
        self.check('CHANGED','TAG_MOVED')

    def test_missing(self):
        self.http=404
        self.check('PENDING')
        self.http=200
        self.check('VERIFIED')
        self.http=404
        self.check('CHANGED','RELEASE_MISSING')

    def test_policy(self):
        self.r['assets']=[]
        self.check('PARTIAL')
        self.r['body']=''
        self.check('CHANGED','NOTES_CHANGED')

    def test_late(self):
        self.r['published_at']='2039-01-01T00:00:00Z'
        self.check('FAILED')

    def test_pre(self):
        self.r['prerelease']=True
        self.check('FAILED')

    def test_wrong_commit(self):
        self.obj['sha']='b'*40
        self.check('FAILED')

    def test_digest(self):
        self.check('VERIFIED')
        self.r['assets'][0]['digest']='sha256:def'
        self.check('CHANGED','ASSET_DIGEST_CHANGED:file')

    def test_same_size_after_gap(self):
        self.check('VERIFIED')
        a=self.r['assets'].pop()
        self.check('CHANGED','ASSET_REMOVED:file')
        self.r['assets']=[dict(a,id=2,digest='sha256:def')]
        r=self.check('CHANGED','ASSET_REPLACED:file')
        self.assertEqual(r['policy_result'],'VERIFIED')
        self.assertEqual(r['since_previous'],['ASSET_ADDED:file'])
        self.assertIn('ASSET_DIGEST_CHANGED:file',r['changes'])

    def test_noise(self):
        self.r['assets'].append(dict(self.r['assets'][0],name='extra',id=3))
        self.check('VERIFIED')
        self.r['assets'].reverse()
        self.r['assets'][0]['download_count']=987
        self.check('VERIFIED')

    def test_missing_overdue(self):
        self.http=404
        self.args[0]='past'
        self.args[3]=1
        self.c.register_release(*self.args)
        self.k='owner:past'
        self.check('FAILED')

    def test_republished(self):
        self.check('VERIFIED')
        self.r['id']=88
        self.check('CHANGED','RELEASE_REPLACED')

    def test_missing_digest(self):
        self.r['assets'][0].pop('digest')
        self.check('VERIFIED')
        self.r['assets'][0]['id']=2
        self.check('CHANGED','ASSET_REPLACED:file')

    def test_lock(self):
        self.assertRaises(ValueError,self.c.register_release,*self.args)
        self.assertRaises(ValueError,self.c.recheck_release,self.k)
        self.check('VERIFIED')
        self.assertRaises(ValueError,self.c.verify_release,self.k)

if __name__=='__main__':
    unittest.main()
