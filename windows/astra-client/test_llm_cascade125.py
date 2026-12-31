"""Use the production dispatcher, resource manager and ledger with a synthetic HTTP transport."""
import io
import json
from pathlib import Path
import socket
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError,URLError

ROOT=Path(__file__).resolve().parent
BASE=ROOT
if '--stage' in sys.argv:
    sys.argv.remove('--stage')
    BASE=ROOT/'out/win125/release'
sys.path[:0]=[str(BASE),str(BASE/'shared')]
import expert_api as api
import works117
import resources125
for module in (api,works117,resources125):
    assert Path(module.__file__).resolve().is_relative_to(BASE.resolve())


class Reply(io.BytesIO):
    status=200
    headers={}


class Cascade(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(socket,'getaddrinfo',side_effect=AssertionError('network disabled')))
        self.enterContext(patch.object(socket.socket,'connect',side_effect=AssertionError('network disabled')))
        self.enterContext(patch.object(api,'build_opener',return_value=self))
        tmp=Path(self.enterContext(tempfile.TemporaryDirectory(dir=ROOT))).resolve()
        self.manager=resources125.ResourceCascadeManager(tmp)
        # Persistence semantics are exercised in memory, without a Windows user key.
        self.disk={}
        self.manager._load=lambda:json.loads(json.dumps(self.disk))
        self.manager._write=lambda content:self.disk.update(content)
        self.store=works117.ClientStore(SimpleNamespace(root=tmp/'temp',guard=lambda p:None))
        self.store.resources125=self.manager
        self.names=['groq','groq_light','nvidia','openrouter','openrouter_free',*api.TEXT_EXTRAS]
        self.keys={n:api.PROVIDERS[n][3]+'fixture_only_'+n*6 for n in self.names if n in api.PROVIDERS}
        self.store.load=lambda:dict(self.keys)
        self.store.client_order=lambda:list(self.order)
        self.store.monitoring=True
        self.calls=[]

    def open(self,req,timeout):
        data=json.loads(req.data)
        provider=next(n for n,v in api.PROVIDERS.items() if v[1]==req.full_url)
        slot=(api.LIGHT if data['model']==api.LIGHT_MODEL else api.FREE
              if provider=='openrouter' and data['model']!=api.PROVIDERS[provider][2] else provider)
        self.calls.append(slot)
        event=self.events[slot]
        if isinstance(event,Exception):raise event
        if isinstance(event,tuple):
            http,message,headers=event
            body=json.dumps({'error':{'message':message,'private':'never-persist-this'}}).encode()
            raise HTTPError(req.full_url,http,'fixture',headers,io.BytesIO(body))
        return Reply(json.dumps({'choices':[dict(message=dict(content=event),finish_reason='stop')]}).encode())

    def ask(self,events,*,accept=None,document=False):
        self.order=list(events)
        self.manager.configure('llm',self.order)
        self.events=events
        prompt=works117._DOCUMENT+'{"target_words":260}' if document else 'Пример запроса.'
        return self.store.answer(prompt,'client',lambda *_:None,lambda:False,accept=accept)

    def trace(self):
        data=self.manager.report()
        self.assertNotIn('never-persist-this',str(data))
        self.assertNotIn('Пример запроса',str(data))
        for key in self.keys.values():self.assertNotIn(key,str(data))
        return [(r['slot'],r['code'],r['reason']) for r in data['events']]

    def test_denial_and_daily_quota(self):
        self.store.document_codes=set()
        result=self.ask({'groq':(401,'',{}),'groq_light':'wrong','nvidia':(402,'',{}),
                         'openrouter':(429,'insufficient_quota',{'Retry-After':'89'}),
                         'openrouter_free':'Текст документа'},document=True)
        self.assertEqual(result,('openrouter_free','Текст документа'))
        self.assertEqual(self.calls,['groq','nvidia','openrouter','openrouter_free'])
        self.assertEqual(self.trace(),[('groq',401,'invalid_key'),('nvidia',402,'quota_exhausted'),
                                      ('openrouter',429,'quota_exhausted'),('openrouter_free',200,'ok')])
        self.assertEqual(self.store.document_codes,{'401','402','429'})
        self.assertGreater(self.store.ledger.rows['nvidia']['until'],time.time()+86390)
        self.assertNotIn('denied',self.store.ledger.rows['nvidia'])
        self.assertGreater(self.store.ledger.rows['openrouter']['until'],time.time()+79)
        self.assertFalse(self.store.available('groq_light'))
        self.assertFalse(self.store.available('nvidia'))
        self.assertIsNone(self.ask({'nvidia':'wrong','openrouter':'wrong'}))
        self.assertTrue(self.manager.exhausted('llm'))
        self.assertEqual(len(self.calls),4)

    def test_transient_and_missing(self):
        self.manager.record('llm','groq',code=403,reason='disabled')
        self.keys.pop('openrouter')
        self.assertEqual(self.ask({'groq':'wrong','openrouter':'wrong','zai':(429,'slow down',{}),
                                   'cerebras':(403,'denied',{}),'cohere':'Готово'}),('cohere','Готово'))
        self.assertEqual(self.calls,['zai','cerebras','cohere'])
        self.assertEqual(self.trace()[-3:],[('zai',429,'rate_limited'),('cerebras',403,'disabled'),('cohere',200,'ok')])
        self.assertAlmostEqual(self.store.ledger.rows['zai']['until']-time.time(),60,delta=5)

    def test_in_context_only_and_rejected(self):
        del self.store.resources125
        self.manager.begin()
        try:
            answer=self.ask({'groq':'не тот ответ','nvidia':URLError(TimeoutError()),
                             'cohere':URLError('network unavailable'),'zai':'Итог'},accept=lambda a:a=='Итог')
            self.assertEqual(answer,('zai','Итог'))
            self.assertEqual(self.trace(),[('groq',0,'rejected'),('nvidia',0,'timeout'),
                                          ('cohere',0,'network'),('zai',200,'ok')])
        finally:self.manager.end()

    def test_invalid_key_and_verified_replacement(self):
        self.assertIsNone(self.ask({'groq':(400,'API_KEY_INVALID',{}),'groq_light':'wrong'}))
        self.assertEqual(self.trace(),[('groq',400,'invalid_key')])
        self.assertEqual(self.calls,['groq'])
        self.assertFalse(self.store.available('groq_light'))
        self.store.ledger.set_daily(1)
        self.store.verified125('groq',replaced=True)
        for key in ('groq','groq_light'):self.manager.reset('llm',key)
        self.assertFalse(self.store.available('groq'))
        self.assertEqual(self.store.ledger.rows['groq']['calls'],1)
        self.store.ledger.set_daily(2)
        self.assertEqual(self.ask({'groq':'Готово'}),('groq','Готово'))

    def test_no_manager_legacy(self):
        del self.store.resources125
        self.assertEqual(self.ask({'groq':'готово'}),('groq','готово'))
        self.assertEqual(self.trace(),[])

    def test_client_chat_and_next_turn(self):
        import client
        c=client.Client(self.manager.home)
        self.addCleanup(c.local.close)
        self.addCleanup(c.asr.close)
        c.mode='cloud'
        c.unlocked=True
        c.settings['order']=['groq','nvidia']
        c.valid={'groq','nvidia'}
        c.s.load=lambda:dict(self.keys)
        self.events={'groq':(401,'',{}),'nvidia':'Свет огибает край препятствия.'}
        a={'text':'Объясни явление дифракции простыми словами','online':False}
        first=c.chat(dict(i=1,**a))['session']
        reply=first['messages'][-1]
        self.assertEqual(reply['text'],self.events['nvidia'])
        self.assertEqual([e['reason'] for e in reply['resourceManifest']['events'] if e['layer']=='llm'],['invalid_key','ok'])
        self.assertNotIn('resourceRequest',reply)
        self.events={'nvidia':(402,'',{})}
        last=c.chat(dict(i=2,sid=first['id'],**a))['session']['messages'][-1]
        self.assertEqual(last['resourceRequest']['layer'],'llm')
        self.assertEqual(self.calls,['groq','nvidia','nvidia'])


if __name__=='__main__':unittest.main()
