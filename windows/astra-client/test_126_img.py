"""RC12.6 offline key probes through the real transport, bridge and temporary DPAPI store."""
import io,json,sys,socket,ssl,tempfile,unittest,threading,contextlib,time
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
if "--stage" in sys.argv:
    sys.argv.remove("--stage")
    HERE=HERE/"out"/"win1226"/"release"
    if not (HERE/"services125.py").exists():raise SystemExit("stage missing")
sys.path[:0]=[str(HERE),str(HERE/"shared")]
import imageproviders125 as api,services125 as services,resourceflow125 as flow,resources125 as resources
HF,HO,ANON="hf_image","horde_image","horde_anon_image"
TOKENS={HF:"hf_"+"F"*26,HO:"qa-horde"+"T"*18}
SCOPE="inference.serverless.write"
MARKER="private-marker-never-in-UI"
def identity(**grants):
    return {"id":"fixture","name":MARKER,"auth":{"accessToken":{"role":"fineGrained","fineGrained":grants}}}

class Reply:
    def __init__(self,status,body,headers):
        self.status=status
        self.getheader=headers.get
        self.read1=self.read=io.BytesIO(body if type(body) is bytes else json.dumps(body).encode()).read

class Probes(unittest.TestCase):
    def setUp(self):
        self.home=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.client=SimpleNamespace(home=self.home,active=None)
        self.enterContext(patch.object(socket,"getaddrinfo",side_effect=AssertionError("network")))
        self.enterContext(patch.object(socket.socket,"connect",side_effect=AssertionError("network")))
        self.enterContext(patch.object(ssl,"create_default_context",return_value=object()))
        self.http=self.enterContext(patch.object(api.http.client,"HTTPSConnection"))
        self.conn=self.http.return_value
        self.log=io.StringIO()
        self.enterContext(contextlib.redirect_stdout(self.log))
        self.enterContext(contextlib.redirect_stderr(self.log))
    def clean(self,value):
        text=str(value)
        self.assertFalse(any(s in text for s in (*TOKENS.values(),MARKER)))
    def tearDown(self):
        self.clean(self.log.getvalue())
        for path in self.home.rglob("*"):
            if path.is_file():self.clean(path.read_bytes())
    def reply(self,status,body=None,**headers):
        self.conn.getresponse.return_value=Reply(status,body if body is not None else {"detail":MARKER},headers)
    def check(self,slot=HF,token=None,consent=True,chat=False):
        args=dict(action="check",slot=slot,key=TOKENS[slot] if token is None else token,volunteerConsent=consent,layer="images")
        data=flow.rpc(self.client,args,True,{},[]) if chat else services.manage(self.home,args,True)
        self.clean(data)
        return data
    def status(self,slot):
        state=services.manage(self.home,dict(action="status"),True)
        self.clean(state)
        return state["providers"][slot]
    def test_format_and_consent_before_any_connection(self):
        for slot,value,reason in [(HF,"","missing"),(HF,"Bearer "+TOKENS[HF],"format"),(HF,"hf_broken value","format"),(HF,TOKENS[HO],"format"),
                                   (HO,"0"*10,"anonymous"),(HO,TOKENS[HF],"format"),(HO,MARKER+"#14","format")]:
            result=self.check(slot,value)
            self.assertFalse(result["ok"])
            self.assertEqual((result["reason"],result["http"]),(reason,0))
        self.assertFalse(self.check(HO,consent=False,chat=True)["ok"])
        self.http.assert_not_called()
    def test_get_only_hf_global_and_dpapi_roundtrip(self):
        self.reply(200,identity(globalPermissions=[],**{"global":[SCOPE],"scoped":[]}))
        r=self.check(HF,"   "+TOKENS[HF]+"  ",chat=True)
        self.assertTrue(r["ok"]);self.assertEqual((r["reason"],r["http"]),("scope_ok",200))
        self.assertIn("Make calls to Inference Providers",r["message"])
        self.assertEqual(self.http.call_args.args[0],"huggingface.co")
        c=self.conn.request.call_args
        self.assertEqual(c.args,("GET","/api/whoami-v2"))
        self.assertIsNone(c.kwargs["body"])
        self.assertTrue(c.kwargs["headers"]["Authorization"]=="Bearer "+TOKENS[HF])
        self.assertEqual(self.conn.request.call_count,1)
        self.assertTrue(services._read(self.home)[HF]["key"]==TOKENS[HF])
        s=self.status(HF)
        self.assertEqual((s["status"],s["quotaType"]),("active","other"))
        self.assertNotIn("$0,10",s["quota"])
    def test_hf_scoped_own_user_only(self):
        for entity,granted in [({"type":"org","name":MARKER},False),({"type":"user","id":"other"},False),
                               ({"type":"user","name":MARKER},True)]:
            self.reply(200,identity(scoped=[{"entity":entity,"permissions":[SCOPE]}]))
            r=self.check()
            self.assertEqual(r["ok"],granted)
            self.assertEqual((r["reason"],r["http"]),("scope_ok" if granted else "scope_missing",200))
    def test_insufficient_scope_blocks_without_revoking_old_credential(self):
        self.reply(200,identity(scoped=[],**{"global":[SCOPE]}));self.assertTrue(self.check()["ok"])
        self.reply(200,identity(scoped=[],**{"global":[]}))
        denied=self.check(token="hf_"+"B"*26)
        self.assertFalse(denied["ok"]);self.assertEqual(self.status(HF)["status"],"active")
        self.assertTrue(services._read(self.home)[HF]["key"]==TOKENS[HF])
        self.reply(200,identity(scoped=[]));self.assertFalse(self.check()["ok"])
        status=self.status(HF)
        self.assertEqual((status["status"],status["reason"]),("disabled","scope_missing"))
        self.reply(200,identity(scoped=[],**{"global":[SCOPE]}));self.assertTrue(self.check()["ok"])
        self.assertEqual(self.status(HF)["status"],"active")
    def test_unknown_scope_not_claimed(self):
        self.reply(200,dict(name=MARKER,id=1))
        r=self.check()
        self.assertTrue(r["ok"]);self.assertEqual(r["reason"],"scope_unknown")
        self.assertIn("не подтверждено",r["message"])
    def test_horde_get_only_personal(self):
        for fields,reason in [({"id":0,"username":"anon#0"},"anonymous"),({"id":5,"username":"user#5 (Shared Key)"},"shared"),
                              ({"id":5,"username":MARKER+"#6"},"response"),({"id":"5","username":MARKER+"#5"},"identity_ok")]:
            self.reply(200,fields)
            result=self.check(HO,chat=True)
            self.assertEqual((result["reason"],result["http"]),(reason,200))
            self.assertEqual(result["ok"],reason=="identity_ok")
        self.assertEqual(self.http.call_args.args[0],"aihorde.net")
        for c in self.conn.request.call_args_list:
            self.assertEqual(c.args,("GET","/api/v2/find_user"))
            self.assertTrue(c.kwargs["headers"]["apikey"]==TOKENS[HO])
            self.assertIn("Client-Agent",c.kwargs["headers"])
            self.assertIsNone(c.kwargs["body"])
        self.assertTrue(services._read(self.home)[HO]["volunteerConsent"])
    def test_redirect_http_error_and_untrusted_body(self):
        for slot in (HF,HO):
            for code,reason in [(301,"redirect"),(400,"http"),(401,"invalid_key"),(402,"quota_exhausted"),(403,"forbidden"),
                                (404,"not_found"),(407,"proxy"),(408,"timeout"),(429,"rate_limited"),(503,"service"),(504,"timeout"),(200,"response")]:
                self.reply(code,(MARKER+TOKENS[slot]).encode(),**{"Retry-After":"42","Location":"https://example.invalid/"})
                count=self.conn.request.call_count
                result=self.check(slot,chat=True)
                self.assertFalse(result["ok"])
                self.assertEqual((result["http"],result["reason"]),(code,reason))
                self.assertIn("HTTP "+str(code),result["message"])
                if code==429:self.assertIn("42",result["message"])
                self.assertEqual(self.conn.request.call_count,count+1)
                self.assertFalse(self.status(slot)["connected"])
    def test_network_diagnostics_do_not_reveal_errors(self):
        for exc,name in [(socket.gaierror,"dns"),(ssl.SSLCertVerificationError,"certificate"),(ssl.SSLError,"tls"),
                         (ConnectionRefusedError,"refused"),(ConnectionResetError,"interrupted"),(TimeoutError,"timeout"),(OSError,"network")]:
            self.conn.connect.side_effect=exc(MARKER+TOKENS[HO])
            data=self.check(HO)
            self.assertEqual((data["reason"],data["http"]),(name,0))
            self.assertFalse(data["ok"])
            for word in ("VPN","CORS","прокси","HTTP-код не получен"):self.assertIn(word,data["message"])
        self.conn.request.assert_not_called()
        self.conn.connect.side_effect=None
        self.conn.getresponse.side_effect=TimeoutError(MARKER)
        self.assertEqual(self.check()["reason"],"timeout")
    def test_dead_first_address_has_budget_for_another_and_tls(self):
        ips=[(socket.AF_INET,socket.SOCK_STREAM,6,"",("192.0.2."+str(i),443)) for i in (1,2)]
        steps=[]
        with patch.object(socket,"getaddrinfo",return_value=ips) as dns,patch.object(socket,"socket") as create:
            from unittest.mock import Mock
            dead,ok,alternate=Mock(),Mock(),Mock()
            dead.connect.side_effect=TimeoutError(MARKER)
            create.side_effect=(dead,ok,alternate)
            entry=(api._HF,443)
            end=time.monotonic()+26
            self.assertIs(api._probe_socket(entry,end,lambda:False,steps.append,False),ok)
            dns.assert_called_once_with(*entry,type=socket.SOCK_STREAM)
            dead.connect.assert_called_once_with(ips[0][4])
            dead.settimeout.assert_called_once_with(3.)
            dead.close.assert_called_once()
            self.assertEqual(steps,["DNS","TCP","TCP","согласование TLS"])
            ok.connect.assert_called_once_with(ips[1][4])
            self.assertGreater(ok.settimeout.call_args.args[0],0)
            self.assertIs(api._probe_socket(entry,end,lambda:False,steps.append,True),alternate)
            alternate.connect.assert_called_once_with(ips[1][4])
            with self.assertRaises(TimeoutError):api._probe_socket(entry,end,lambda:True,steps.append,False)
            self.assertEqual(create.call_count,3)
    def test_rate_limit_preserves_credential_and_retry_after(self):
        self.reply(200,identity(scoped=[],**{"global":[SCOPE]}));self.assertTrue(self.check()["ok"])
        now=int(resources.time.time())
        self.reply(429,**{"Retry-After":"40"})
        self.assertFalse(self.check()["ok"])
        gates=resources.ResourceCascadeManager(self.home,clock=lambda:now+1)
        self.assertEqual(gates.status("images",HF),"rate_limited")
        gates.clock=lambda:int(resources.time.time())+41
        self.assertEqual(gates.status("images",HF),"active")
        self.reply(429,{"error":"quota_exceeded"})
        self.assertEqual(self.check()["reason"],"quota_exhausted")
        self.assertTrue(self.status(HF)["connected"])
    def test_provider_403_scope_only_no_policy_fallback(self):
        for detail,allowed in [("This authentication method does not have sufficient permissions to call Inference Providers",True),
                               ("invalid token content moderation",False)]:
            self.reply(403,{"error":detail})
            with self.assertRaises(ValueError) as error:api.generate(HF,TOKENS[HF],"a sunlit hill",threading.Event())
            self.assertEqual(isinstance(error.exception,api.TryNext),allowed)
            if allowed:self.assertEqual(error.exception.reason,"scope_missing")
            self.clean(error.exception)
    def test_one_extra_get_on_network_failure_and_reuse_verified_context(self):
        self.conn.connect.side_effect=[socket.gaierror(MARKER),None,None,None]
        self.reply(200,identity(**{"global":[SCOPE]}))
        self.assertTrue(self.check(HF)["ok"])
        self.assertEqual(self.conn.connect.call_count,2)
        self.assertEqual(self.conn.request.call_count,1)
        self.conn.getresponse.side_effect=[TimeoutError(MARKER),Reply(200,{"id":7,"username":"qa#7"},{})]
        self.assertTrue(self.check(HO)["ok"])
        self.assertEqual(self.conn.connect.call_count,4)
        self.assertEqual(self.conn.request.call_count,3)
        self.assertEqual(api.ssl.create_default_context.call_count,1)
        self.assertTrue(all(c.args[0]=="GET" for c in self.conn.request.call_args_list))
        for i,c in enumerate(self.http.call_args_list):
            self.assertLessEqual(c.kwargs["timeout"],14 if i%2 else 26)
    def test_no_retry_of_denials_certificate_or_uncertain_failure_after_send(self):
        self.conn.connect.side_effect=ssl.SSLCertVerificationError(MARKER)
        self.assertEqual(self.check()["reason"],"certificate")
        self.assertEqual(self.http.call_count,1)
        self.conn.connect.side_effect=None
        self.conn.getresponse.side_effect=ConnectionResetError(MARKER)
        self.assertEqual(self.check()["reason"],"interrupted")
        self.assertEqual(self.http.call_count,2)
        self.conn.getresponse.side_effect=TimeoutError(MARKER)
        self.assertEqual(self.check()["reason"],"timeout")
        self.assertEqual(self.http.call_count,4)
    def test_slow_cert_store_and_no_late_get(self):
        entered,release,finished=threading.Event(),threading.Event(),threading.Event()
        def delayed():
            entered.set();release.wait(2);finished.set();return object()
        with patch.object(api.ssl,"create_default_context",side_effect=delayed):
            started=time.monotonic()
            try:
                with self.assertRaises(api.TryNext) as err:api._request("huggingface.co","/api/whoami-v2",TOKENS[HF],timeout=.2)
                self.assertEqual(err.exception.reason,"timeout")
                self.assertIn("подготовка TLS",str(err.exception))
                self.assertTrue(entered.is_set())
                self.assertLess(time.monotonic()-started,1.8)
            finally:
                release.set();finished.wait(2)
                with api._TLS_LOCK:pass
        self.http.assert_not_called()
    def test_cancellation_prevents_fallback(self):
        cancel=threading.Event()
        def fail():
            cancel.set()
            raise TimeoutError(MARKER)
        self.conn.connect.side_effect=fail
        with self.assertRaises(ValueError):api._request("aihorde.net","/api/v2/find_user",TOKENS[HO],cancel)
        self.assertEqual(self.http.call_count,1)
        self.conn.request.assert_not_called()
    def test_anonymous_mode_disabled_by_default_and_no_credential_storage(self):
        state=self.status(ANON)
        self.assertFalse(state["connected"]);self.assertEqual(state["quotaType"],"free")
        for kwargs in ({},{"volunteerConsent":False},{"volunteerConsent":True,"key":TOKENS[HO]}):
            self.assertFalse(services.manage(self.home,dict(action="check",slot=ANON,**kwargs),True)["ok"])
        self.assertFalse(api.check(ANON,"")[0])
        with self.assertRaises(ValueError):api.generate(ANON,"","an orange cat",threading.Event())
        self.http.assert_not_called()
        self.reply(200,identity(**{"global":[SCOPE]}));self.assertTrue(self.check()["ok"])
        self.reply(200,dict(message="OVERLOADED"))
        args=dict(action="check",slot=ANON,layer="images",volunteerConsent=True)
        self.assertFalse(flow.rpc(self.client,args,True,{},[])["ok"])
        self.assertNotIn(ANON,services._read(self.home))
        self.reply(200,dict(message="OK"))
        result=flow.rpc(self.client,args,True,{},[])
        self.assertTrue(result["ok"]);self.assertEqual(result["reason"],"heartbeat_ok")
        self.assertEqual(list(services._read(self.home)),[HF,ANON])
        self.assertEqual(services._read(self.home)[ANON],{"volunteerConsent":True})
        self.assertNotIn("0"*10,str(services.manage(self.home,dict(action="status"),True)))
        self.assertEqual(self.http.call_args.args[0],"aihorde.net")
        req=self.conn.request.call_args
        self.assertEqual(req.args,("GET","/api/v2/status/heartbeat"))
        self.assertNotIn("apikey",req.kwargs["headers"]);self.assertNotIn("Authorization",req.kwargs["headers"])
        self.assertTrue(services.manage(self.home,dict(action="remove",slot=ANON),True)["ok"])
        self.assertEqual(list(services._read(self.home)),[HF])
    def test_anonymous_public_header_only_in_single_horde_submission(self):
        from PIL import Image
        import base64
        buf=io.BytesIO();Image.new("RGB",(4,4),"blue").save(buf,"PNG")
        pic=base64.b64encode(buf.getvalue()).decode()
        job="00000000-0000-4000-8000-0123456789ab"
        self.conn.getresponse.side_effect=[Reply(202,{"id":job},{}),Reply(200,{"done":True},{}),
                 Reply(200,{"done":True,"generations":[{"img":pic,"state":"ok","censored":False}]},{})]
        with patch.object(api,"_POLL",0):
            raw=api.generate(ANON,"","a simple test",threading.Event(),volunteer_consent=True)
        self.assertEqual(raw,buf.getvalue())
        calls=self.conn.request.call_args_list
        self.assertEqual([c.args[0] for c in calls],["POST","GET","GET"])
        self.assertEqual(calls[0].args[1],"/api/v2/generate/async")
        self.assertTrue(json.loads(calls[0].kwargs["body"])["shared"])
        self.assertTrue(json.loads(calls[0].kwargs["body"])["trusted_workers"])
        self.assertEqual(calls[0].kwargs["headers"]["apikey"],"0"*10)
        self.assertTrue(all(c.args[0]=="aihorde.net" for c in self.http.call_args_list))
        for c in calls[1:]:
            self.assertNotIn("apikey",c.kwargs["headers"])
            self.assertNotIn("find_user",c.args[1])
    def test_no_anonymous_submission_when_unselected_or_revoked(self):
        from PIL import Image
        self.client.stream=None
        self.client.job124=SimpleNamespace(checkpoint=lambda *a:True)
        self.client.access_state118=lambda:dict(internet=True)
        self.client.cancel=threading.Event()
        request=dict(text="Нарисуй луну",i=1,online=True)
        with patch.object(api,"generate") as gen:
            services.create(self.client,request,"moon");gen.assert_not_called()
            self.reply(200,dict(message="OK"))
            services.manage(self.home,dict(action="check",slot=ANON,volunteerConsent=True),True)
            buf=io.BytesIO();Image.new("RGB",(4,4),"blue").save(buf,"PNG");gen.return_value=buf.getvalue()
            _,result=services.create(self.client,request,"moon")
            self.assertIn("generated125",result)
            token=gen.call_args.args[3]
            gen.assert_called_once_with(ANON,"","moon",token,volunteer_consent=True)
            self.assertIs(token.parent,self.client.cancel)
            self.assertFalse(token.is_set())
            self.client.cancel.set()
            self.assertTrue(token.is_set())
            self.client.cancel.clear()
            services.manage(self.home,dict(action="remove",slot=ANON),True)
            services.create(self.client,request,"moon");self.assertEqual(gen.call_count,1)

if __name__=="__main__":unittest.main()
