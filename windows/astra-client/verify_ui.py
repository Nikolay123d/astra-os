"""Disposable integration harness. Both the transport fixture and driver stay outside the release."""
from prepare import *
with __import__("tempfile").TemporaryDirectory(dir=O,ignore_cleanup_errors=True) as tmp:
    path=Path(tmp)
    shutil.copytree(base,path,dirs_exist_ok=True)
    (path/"client.py").write_text(change(C/"client.py",[
       ('HOME=Path(os.environ["LOCALAPPDATA"])/"AstraOS"/"Profile"','HOME=Path(__file__).parent/"tmpdata"'),
       ('    client=Client(HOME)','    client=Client(HOME)\n    client.verify=lambda p,k:"OK"\n    api.call=lambda *args,**kw:("Ответ получен","")')]),"utf8")
    (path/"Client.cs").write_text(change(C/"Client.cs",[
        ('AstraOS.Client','AstraOS.QA.'+path.name),
        ('"AstraOS","Profile"','"AstraOS-QA","Profile"'),
        ('app.StartService();','app.StartService();app.Shown+=async (sender,ev)=>await app.Test();'),
    ]).rstrip()[:-1]+r"""
    async System.Threading.Tasks.Task Test(){
        string stage="init";
        try{
            for(int t=0;t<200&&chat.CoreWebView2==null;t++)await System.Threading.Tasks.Task.Delay(100);
            var core=chat.CoreWebView2;
            Func<string,System.Threading.Tasks.Task> wait=async condition=>{
                for(int t=0;t<130;t++){
                    if(await core.ExecuteScriptAsync("(()=>{try{return !!("+condition+")}catch(e){return false}})()")=="true")return;
                    await System.Threading.Tasks.Task.Delay(120);
                }
                throw new Exception(condition+" "+await core.ExecuteScriptAsync("String(window.voiceMsg)+\x22 · \x22+String(window.spriteStatus)+\x22 · \x22+document.body.innerText.slice(0,90)"));
            };
            stage="load";await wait("config&&config.providers&&$('provider').length===4&&$('signups').children.length===4&&!$('image')");
            stage="avatar";await wait("frame.contentWindow.AstraOverlay?.station");
            File.AppendAllText("qa.txt","3D "+await core.ExecuteScriptAsync("frame.contentWindow.AstraOverlay.station")+"\n");
            if(!File.Exists("again")){
                stage="gate";await wait("$('chat').hidden&&$('enter').disabled");
                using(var f=File.Create("gate.png"))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
                for(int i=0;i<4;i++){
                    stage="key "+i;
                    await core.ExecuteScriptAsync("select(order["+i+"]);$('key').value=['gsk_','AIza','sk-or-','nvapi-']["+i+"]+'fixture_value_only_12345';$('test').click()");
                    await wait("!testing.size&&config.states[order["+i+"]]==='OK'");
                }
                stage="enter";await core.ExecuteScriptAsync("$('enter').click()");
                await wait("active&&!$('chat').hidden");
                stage="send";await core.ExecuteScriptAsync("$('voice').checked=false;$('draft').value='Тест клиента';$('send').requestSubmit()");
                await wait("$('messages').textContent.includes('Ответ получен')");
                File.WriteAllText("again","1");
            }else{
                stage="restart";await wait("active && $('messages').textContent.includes('Ответ получен') && $('active').length===4");
            }
            stage="speech";await core.ExecuteScriptAsync("window.voiceMsg='sent';rpc('voice',{line:'Привет, я Астра.'}).then(r=>{window.voiceMsg=r.error||r.wav?.slice(0,8);window.voiceOK=r.wav?.startsWith('UklG')});true");
            await wait("window.voiceOK===true");
            File.AppendAllText("qa.txt","PASS Russian WAV\n");
            stage="stockfish";
            if(File.Exists(Path.Combine(Root,"OperaBoard.exe"))){
                await core.ExecuteScriptAsync("$('chess').click()");
                await wait("$('inside').textContent.includes('Новая партия')&&$('inside').textContent.includes('Доиграть в Opera')");
                await core.ExecuteScriptAsync("Array.from($('inside').querySelectorAll('button')).find(b=>b.textContent==='Ход Астры').click()");
                await wait("$('inside').textContent.includes('Сыграла')");
                await core.ExecuteScriptAsync("$('closemodal').click()");
                File.AppendAllText("qa.txt","Stockfish OK\n");
            }
            stage="desk";await core.ExecuteScriptAsync("work(true)");
            await System.Threading.Tasks.Task.Delay(2300);
            using(var f=File.Create("chat.png"))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
            WindowState=FormWindowState.Minimized;
            for(int t=0;t<100&&!guide.Visible;t++)await System.Threading.Tasks.Task.Delay(100);
            if(!guide.Visible||!guide.TopMost)throw new Exception("invisible desktop");
            await wait("window.spriteStatus==='ready'");
            await System.Threading.Tasks.Task.Delay(1500);
            File.AppendAllText("qa.txt","PASS chat, desk, topmost\n");
        }catch(Exception e){File.AppendAllText("qa.txt","ERROR "+stage+" "+e.Message+"\n");}
        Close();
    }
}""","utf8")
    d=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")
    refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
    refs+=[str(d/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
    refs+=[str(path/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
    args=[d/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe","/win32icon:Astra.ico","/out:"+str(path/"QA.exe"),*["/r:"+n+".dll" for n in refs],path/"Client.cs"]
    for f in (O/"src").glob("*.cs"):
        (path/f.name).write_text(f.read_text("utf8").replace('"AstraOS",','"AstraOS-QA",').replace("testProfile ?? data",'Path.Combine(Root,"wv")').replace("testProfile??data",'Path.Combine(Root,"wv")'),"utf8")
        args.append(path/f.name)
    subprocess.run(args,check=True)
    for _ in range(2):
        try:subprocess.run([path/"QA.exe"],cwd=path,timeout=150,check=True)
        finally:
            for n in ["gate.png","chat.png","qa.txt"]:
                if (path/n).exists():put(path/n,O)
        report=(path/"qa.txt").read_text("utf8")
        print(report,flush=True)
        assert not "ERROR" in report
    assert report.count("PASS")==4
