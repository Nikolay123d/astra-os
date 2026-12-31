"""Offline contract checks. --http separately checks unauthenticated status only."""
from io import BytesIO
import json
from pathlib import Path
import socket
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import build_opener,ProxyHandler,Request

ROOT=Path(__file__).resolve().parent
BASE=ROOT
if '--stage' in sys.argv:
    sys.argv.remove('--stage')
    BASE=ROOT/'out/win1224/release'
sys.path[:0]=[str(BASE),str(BASE/'shared')]
import expert_api as api
assert Path(api.__file__).resolve().is_relative_to(BASE.resolve())

EXPECTED={
    'zai':('https://api.z.ai/api/paas/v4/chat/completions','glm-4.7-flash'),
    'cerebras':('https://api.cerebras.ai/v1/chat/completions','gpt-oss-120b'),
    'cohere':('https://api.cohere.ai/compatibility/v1/chat/completions','command-a-plus-05-2026')
}


class Fixture(BytesIO):
    status=200
    headers={'x-ratelimit-remaining-requests':'8'}


class Tests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(socket,'getaddrinfo',side_effect=AssertionError('network disabled')))
        self.enterContext(patch.object(socket.socket,'connect',side_effect=AssertionError('network disabled')))
        self.enterContext(patch.object(api,'build_opener',return_value=self))
        tmp=Path(self.enterContext(tempfile.TemporaryDirectory(dir=ROOT)))
        self.store=api.Store(type('TestProfile',(),dict(root=tmp/'temp',guard=lambda self,p:None))())
        self.store.ledger.save=lambda:None
        self.keys={n:api.PROVIDERS[n][3]+'fixture_only_'+n*6 for n in EXPECTED}
        self.store.load=lambda:dict(self.keys)
        self.store.client_order=lambda:[n for n in self.store.order() if api.credential(n) in self.keys]
        self.calls=[]
        self.status={}
        self.answer='Готово'

    def open(self,req,timeout):
        name=next(k for k,(url,model) in EXPECTED.items() if url==req.full_url)
        body=json.loads(req.data)
        self.calls.append((name,body))
        self.assertEqual(req.get_header('Authorization'),'Bearer '+self.keys[name])
        self.assertEqual(body['model'],EXPECTED[name][1])
        self.assertNotIn('tools',body)
        self.assertFalse(body['stream'])
        self.assertNotIn(self.keys[name],str(body))
        if name in self.status:
            raise HTTPError(req.full_url,self.status[name],'',{'Retry-After':'60'},BytesIO())
        return Fixture(json.dumps({'choices':[{'message':{'content':self.answer},'finish_reason':'stop'}]}).encode())

    def test_explicit_checks(self):
        for n in EXPECTED:
            result=self.store.action(dict(action='test',provider=n))
            self.assertTrue(result.get('ok'),result)
        z,c,h=[body for _,body in self.calls]
        self.assertEqual(z['thinking'],{'type':'disabled'})
        self.assertEqual(c['reasoning_effort'],'low')
        self.assertEqual(c['max_completion_tokens'],240)
        self.assertNotIn('max_tokens',c)
        self.assertEqual(h['reasoning_effort'],'none')
        rows={r['slot']:r for r in self.store.quotas()['rows']}
        for name in EXPECTED:
            self.assertEqual(rows[name]['state'],'OK')
            self.assertEqual(rows[name]['calls'],1)
            self.assertEqual(rows[name]['requests'],8)

    def test_cascade(self):
        self.status={'zai':429,'cerebras':402}
        def ask():
            return self.store.answer('Сколько будет два плюс два?', 'client',lambda *_:None,lambda:False)
        self.assertEqual(ask(),('cohere',self.answer))
        self.assertEqual([n for n,_ in self.calls],list(EXPECTED))
        self.assertFalse(self.store.available('zai'))
        self.assertFalse(self.store.available('cerebras'))
        self.assertTrue(self.store.ledger.rows['cerebras']['denied'])
        self.assertGreater(self.store.ledger.rows['zai']['until'],time.time()+50)
        self.assertEqual(ask(),('cohere',self.answer))
        self.assertEqual(len(self.calls),4)
        self.keys.clear()
        self.assertIsNone(ask())
        self.assertEqual(len(self.calls),4)

    def test_reject_foreign_and_leaked_keys(self):
        for n in EXPECTED:
            self.assertFalse(api.valid(n,'gsk_'+'test'*8))
            self.assertFalse(api.valid(n,''))
            self.assertFalse(api.valid(n,'x'*30+'\n'))
            a,e=api.call(n,self.keys[n],'example '+self.keys['cerebras'])
            self.assertTrue(e)
            self.assertFalse(a)
        self.assertFalse(self.calls)
        self.answer=self.keys['cohere']
        self.assertFalse(api.call('cohere',self.keys['cohere'],'Test')[0])

    def test_invalid_key_does_not_replace_old(self):
        self.status={'zai':401}
        old=self.store.load()
        self.store.load=lambda:old
        with patch.object(self.store,'update') as write,patch.dict(self.keys,zai=old['zai']+'X'):
            reply=self.store.action(dict(action='save',provider='zai',key=self.keys['zai'],free=True))
            self.assertIn('401',reply['error'])
            self.assertTrue(self.store.available('zai'))
            write.assert_not_called()


def anonymous():
    # No key loading, no generated tokens, no client profile and no redirects.
    ok=True
    for n,(url,model) in EXPECTED.items():
        assert api.PROVIDERS[n][1:3]==(url,model)
        t=time.monotonic()
        try:
            with build_opener(ProxyHandler({}),api.NoRedirect(),api.ExpertHTTPS()).open(
                    Request(url,b'{}',{'Content-Type':'application/json'}),timeout=7) as reply:
                status=reply.status
        except HTTPError as e:
            status=e.code
            e.close()
        except OSError as e:status=type(e).__name__
        print(n,status,round(time.monotonic()-t,3),flush=True)
        ok=ok and status==401
    return ok


if __name__=='__main__':
    if sys.argv[1:]==['--http']:raise SystemExit(0 if anonymous() else 1)
    unittest.main()
