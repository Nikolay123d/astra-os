"""Disposable WinForms/WebView2 UI QA on the staged RC2 client. Run with python -B -X utf8 verify112.py."""
import json, os, shutil, struct, subprocess, tempfile
from pathlib import Path

C=Path(__file__).resolve().parent
O=C/"out/win112"
base=O/"release"
D=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")
src=C/"out/win110/src"
sources=["AstraDesk.cs","ChatWindow.cs","DesktopShot.cs","Programs.cs","VisualActions.cs","WindowControl.cs"]
png_names="offer tour tour-next home chat planner memory browser models tools settings live".split()
hooks=r"""
(()=>{
 const issues=[];
 window.__qa={issues,played:[],ended:0};
 function problem(x){issues.push(String(x).split('\n')[0].replace(/[a-z]:[\\/][^"']*/ig,'<local>').slice(0,320))}
 addEventListener("error",e=>{if(e.message)problem(e.message+" ["+(e.filename||"").split('/').pop()+":"+e.lineno+":"+e.colno+"]")});
 addEventListener("unhandledrejection",e=>problem("promise: "+(e.reason?.message||e.reason)));
 if(self!==top)return;
 const play=HTMLMediaElement.prototype.play;
 HTMLMediaElement.prototype.play=function(){
   this.volume=0;
   this.addEventListener("playing",()=>__qa.played.push([this.src.startsWith("data:audio/wav"),this.playbackRate]),{once:true});
   this.addEventListener("ended",()=>__qa.ended++,{once:true});
   return play.call(this);
 };
})();
"""
# Only the disposable test host is compiled. Product assets and JS run directly from stage links.
body=r"""
    string qaStage="loading";
    CoreWebView2 qaCore;
    void Log112(string line){File.AppendAllText("qa.txt",line+"\n");}
    async System.Threading.Tasks.Task Errors112(){
        if(qaCore==null)return;
        var errors=await qaCore.ExecuteScriptAsync("(()=>{let a=window.__qa?.issues||[];try{a=a.concat(document.querySelector('iframe')?.contentWindow?.__qa?.issues||[])}catch(e){}return a})()");
        if(errors!="[]"&&errors!="null")throw new Exception("JS "+errors);
    }
    async System.Threading.Tasks.Task Wait112(string condition,int timeout=35){
        var watch=Stopwatch.StartNew();
        var check="(()=>{try{return !!("+condition+")}catch(e){return false}})()";
        while(watch.Elapsed.TotalSeconds<timeout){
            if(await qaCore.ExecuteScriptAsync(check)=="true"){await Errors112();return;}
            await Errors112();
            await System.Threading.Tasks.Task.Delay(130);
        }
        Log112("STATE "+await qaCore.ExecuteScriptAsync("[document.readyState,window.__qa,typeof talking!='undefined'&&talking,document.getElementById('speechStatus')?.innerText,document.getElementById('status')?.innerText,document.getElementById('phase')?.innerText,typeof pending!=='undefined'&&pending.size,window.Shell112?.view,document.getElementById('tourCount')?.innerText]"));
        throw new Exception("Timeout: "+condition);
    }
    async System.Threading.Tasks.Task Run112(string code){
        var status=await qaCore.ExecuteScriptAsync("(()=>{try{"+code+";return true}catch(e){return String(e.message)}})()");
        if(status!="true")throw new Exception("JS command: "+status);
    }
    async System.Threading.Tasks.Task Shot112(string name){
        await System.Threading.Tasks.Task.Delay(500);
        await Errors112();
        var dims=await qaCore.ExecuteScriptAsync("[innerWidth,innerHeight,document.documentElement.scrollWidth,Shell112.view]");
        using(var file=File.Create(name+".png"))
            await qaCore.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,file);
        Log112("SHOT "+name+" "+dims);
    }
    async System.Threading.Tasks.Task Tab112(string button,string name){
        qaStage=name;
        await Run112("$('"+button+"').click()");
        await Wait112("Shell112.view==='"+name+"'&&!$('"+(name=="chat"?"conversation112":name+"View")+"').hidden");
    }
    async System.Threading.Tasks.Task Qa112(){
        bool second=File.Exists("again");
        try{
            Log112(second?"START restart":"START first launch");
            var initTimer=Stopwatch.StartNew();
            for(int i=0;i<1400&&chat.CoreWebView2==null;i++)await System.Threading.Tasks.Task.Delay(100);
            Log112("controller wait ms "+initTimer.ElapsedMilliseconds);
            qaCore=chat.CoreWebView2;
            Log112("controller "+(qaCore!=null));
            if(qaCore==null)throw new Exception("WebView2 initialization");
            await Wait112("window.__qa&&active&&config.mode==='commands'&&!$('chat').hidden&&window.Shell112&&window.AstraTour&&listening==='off'",65);
            WindowState=FormWindowState.Normal;
            // The frameless shell reserves a DPI-scaled resize rim on every side.
            ClientSize=new Size(1280+Padding.Horizontal,800+Padding.Vertical);
            chat.ZoomFactor=1;
            await System.Threading.Tasks.Task.Delay(250);
            if(chat.Width!=1280||chat.Height!=800)
                ClientSize=new Size(ClientSize.Width+1280-chat.Width,ClientSize.Height+800-chat.Height);
            await Wait112("innerWidth===1280&&innerHeight===800");
            Log112("WebView2 "+environment.BrowserVersionString+" chat "+chat.Width+"x"+chat.Height);
            if(!second){
                qaStage="guide offer";
                await Wait112("$('tour112')?.open");
                await Shot112("offer");
                qaStage="guide start";
                await Run112("$('startGuide').click()");
                await Wait112("AstraTour.active&&Shell112.view==='chat'&&$('tourNext')&&!$('tourNext').disabled&&__qa.played.some(p=>p[0])",80);
                await Shot112("tour");
                qaStage="guide next";
                await Run112("$('tourNext').click()");
                await Wait112("AstraTour.active&&Shell112.view==='settings'&&!$('tourPrev').disabled");
                await Shot112("tour-next");
                qaStage="guide prev";
                await Run112("$('tourPrev').click()");
                await Wait112("AstraTour.active&&Shell112.view==='chat'");
                qaStage="guide stop";
                for(int n=2;n<=10;n++){
                    await Run112("$('tourNext').click()");
                    await Wait112("AstraTour.active&&$('tourCount').innerText==='Шаг "+n+" из 10'");
                    await System.Threading.Tasks.Task.Delay(190);
                }
                await Run112("$('tourPause').click()");
                await Wait112("!talking&&$('tourPause').innerText.includes('начала')");
                Log112("PASS ten tour screens and pause");
                await Run112("$('tourStop').click()");
                await Wait112("!AstraTour.active&&!talking&&listening==='off'");
                Log112("PASS start, WAV playback, next, prev, stop");
                await Tab112("prefs112","settings");
                await Run112("$('again112').click()");
                await Wait112("$('tour112').open");
                await Run112("$('skipGuide').click()");
                await Wait112("!$('tour112').open&&!AstraTour.active");
                await Tab112("talk112","chat");
                await Wait112("$('quick112')&&$('messages').innerText.includes('Привет')");
                await Wait112("$('messages').scrollHeight<=$('messages').clientHeight+1&&$('messages').scrollWidth<=$('messages').clientWidth+1");
                await Shot112("home");
                await Run112("$('modelChoice112').click()");
                await Wait112("Shell112.view==='models'&&!$('chooseLocal112').hidden");
                await Tab112("talk112","chat");
                qaStage="chat command";
                await Run112("$('voice').checked=false;$('draft').value='4 + 3';$('send').requestSubmit()");
                await Wait112("!working&&sessions[0]?.messages.at(-1)?.text==='7'&&$('messages').textContent.includes('7')");
                await Shot112("chat");
                await Tab112("web","browser");
                await Wait112("web&&$('browserView').querySelector('input')&&$('browserView').querySelector('canvas')");
                await Wait112("$('browserView').clientHeight>695");
                await Shot112("browser");
                await Tab112("plan112","planner");
                await Wait112("$('plDates').children.length===7&&$('plList').querySelector('.pl-empty button')");
                await Run112("$('plNew').click()");
                await Wait112("$('plEditor').open");
                await Run112("$('plText').value='Подготовить маршрут прогулки';$('plDate').value=new Date().toLocaleDateString('sv-SE');$('plClock').value='16:00';$('plLead').value='-1';$('plSave').click()");
                await Wait112("!$('plEditor').open&&$('plList').textContent.includes('Подготовить маршрут')");
                await Shot112("planner");
                await Run112("document.querySelector('.pl-task .pl-check').click()");
                await Wait112("document.querySelector('.pl-task.pl-done')");
                await Run112("$('plWeek').click()");
                await Wait112("$('plWeek').getAttribute('aria-pressed')==='true'&&document.querySelector('.pl-group')");
                Log112("PASS planner saved, checked, switched to week");
                await Tab112("memory","memory");
                await Wait112("$('records112').children.length>0");
                await Run112("$('add112').click()");
                await Wait112("$('modal').open&&$('inside').querySelector('textarea')");
                await Run112("$('inside').querySelector('textarea').value='Люблю прогулки';$('inside').querySelector('.primary').click()");
                await Wait112("!$('modal').open&&$('records112').textContent.includes('Люблю прогулки')");
                await Run112("document.querySelector('.record112 button').click()");
                await Wait112("$('modal').open&&$('inside').querySelector('textarea')?.value==='Люблю прогулки'");
                await Run112("$('inside').querySelector('textarea').value='Люблю прогулки по Праге';$('inside').querySelector('.primary').click()");
                await Wait112("!$('modal').open&&$('records112').textContent.includes('прогулки по Праге')&&document.querySelectorAll('.record112').length===1");
                await Shot112("memory");
                await Run112("$('find112').value='Велосипед';$('find112').dispatchEvent(new Event('input'))");
                await Wait112("!document.querySelector('.record112')");
                Log112("PASS note add, edit and filter");
                await Tab112("models","models");
                await Wait112("$('machines112').textContent.includes('Qwen3')");
                await Shot112("models");
                await Run112("$('inCloud112').click()");
                await Wait112("!$('providers112').hidden&&$('slots112').children.length>=4");
                await Tab112("more112","tools");
                await Wait112("$('toolGrid').children.length>=6");
                await Shot112("tools");
                await Tab112("prefs112","settings");
                await Wait112("$('device112').options.length>0&&$('speaker112').value==='kseniya'&&!$('wake112').checked&&listening==='off'");
                await Shot112("settings");
                qaStage="voice playback";
                await Run112("__qa.played=[];__qa.ended=0;$('sample112').click()");
                await Wait112("__qa.played.some(p=>p[0]&&Math.abs(p[1]-1.16)<.001)&&__qa.ended>0&&!talking",110);
                await Run112("$('speechSettings').click()");
                await Wait112("$('speechDialog').open&&$('pace').value==='1.16'");
                await Run112("$('pace').value='1.08';$('pace').dispatchEvent(new Event('change'))");
                await Wait112("config.speech.rate===1.08");
                await Run112("$('closeSpeech').click()");
                Log112("PASS voice playback and speed, microphone off");
                await Tab112("talk112","chat");
                qaStage="3D";
                await Run112("if(!$('chat').classList.contains('live112'))$('scene112').click()");
                await Wait112("$('chat').classList.contains('live112')&&frame.contentWindow.AstraOverlay?.station==='AstraStudio'",55);
                await Shot112("live");
                File.WriteAllText("again","1");
            }else{
                qaStage="restart";
                await System.Threading.Tasks.Task.Delay(1700);
                await Wait112("!$('tour112')?.open&&!AstraTour.active&&config.speech.rate===1.08&&listening==='off'&&sessions[0]?.messages.at(-1)?.text==='7'");
                await Tab112("memory","memory");
                await Wait112("$('records112').textContent.includes('прогулки по Праге')");
                await Tab112("plan112","planner");
                await Wait112("document.querySelector('.pl-done')?.textContent.includes('Подготовить маршрут')");
                Log112("PASS restart, skipped tour, note, task, speech rate, calculator history");
            }
            await Errors112();
            Log112("COMPLETE");
        }catch(Exception e){
            Log112("ERROR "+qaStage+" "+e.Message);
            qaStage="failure";
        }
        if(qaStage=="failure"&&qaCore!=null)try{using(var file=File.Create("failure.png"))await qaCore.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,file);}catch{}
        Close();
    }
}
"""

def patch(file,*pairs):
    text=file.read_text("utf-8-sig")
    for before,after in pairs:
        if before not in text: raise RuntimeError(f"Missing QA hook: {file.name} {before}")
        text=text.replace(before,after)
    return text

def run():
    assert (base/"version.txt").read_text().strip()=="1.1.1-rc2"
    assert (base/"web/shell112.js").is_file()
    with tempfile.TemporaryDirectory(dir=O,ignore_cleanup_errors=True,prefix="ui112-") as tmp:
        path=Path(tmp)
        # Read-only links for runtime and app assets. All mutable output is in this temp root.
        shutil.copytree(base,path,dirs_exist_ok=True,copy_function=os.link,
                        ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
        profile=path/"isolated"
        profile.mkdir()
        cs=patch(C/"Client.cs",
            ("AstraOS.Client","AstraOS.QA."+path.name),
            ('Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AstraOS","Profile")',
             'Path.Combine(Root,"isolated","AstraOS","Profile")'),
            ('app.StartService();','app.StartService();app.Shown+=async (sender,ev)=>await app.Qa112();'),
            ('string op=(string)req["op"];','''string op=(string)req["op"];
            if(op=="listen"&&req.ContainsKey("mode")&&new[]{"talk","patrol"}.Contains(Convert.ToString(req["mode"]))){
                File.AppendAllText("qa.txt","ERROR microphone activation attempted\\n");return true;
            }'''),
            ('if(cmd=="mic"){Listen();return true;}','if(cmd=="mic"){File.AppendAllText("qa.txt","ERROR native microphone\\n");return true;}'))
        (path/"Client.cs").write_text(cs.rstrip()[:-1]+body,"utf8")
        args=[D/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe",
              "/win32icon:Astra.ico","/out:"+str(path/"QA.exe")]
        refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
        refs+=[str(D/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
        refs+=[str(path/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
        args.extend("/r:"+s+".dll" for s in refs)
        args.extend([path/"Client.cs",C/"BrowserCommands.cs"])
        for name in sources:
            code=(src/name).read_text("utf-8-sig").replace('"AstraOS","programs.txt"','AppDomain.CurrentDomain.BaseDirectory,"programs.txt"')
            if name=="ChatWindow.cs":
                code=patch(src/name,
                     ("testProfile ?? data",'Path.Combine(Root,"wv")'),
                     ("testProfile??data",'Path.Combine(Root,"wv")'),
                     ("var core = chat.CoreWebView2; Map(core);",
                      "var core = chat.CoreWebView2; Map(core);core.IsMuted=true;await core.AddScriptToExecuteOnDocumentCreatedAsync("+json.dumps(hooks,ensure_ascii=False)+");"))
            (path/name).write_text(code,"utf8")
            args.append(path/name)
        subprocess.run(args,cwd=C,check=True)
        env=dict(os.environ,LOCALAPPDATA=str(profile),USERPROFILE=str(profile),APPDATA=str(profile),
                 WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--disable-gpu --disable-background-timer-throttling --disable-renderer-backgrounding --force-device-scale-factor=1 --mute-audio --autoplay-policy=no-user-gesture-required")
        env.pop("WEBVIEW2_USER_DATA_FOLDER",None)
        for turn in (1,2):
            if turn==2:
                # Let the previous WebView processes flush their user-data directory.
                import time
                time.sleep(6)
            try:
                subprocess.run([path/"QA.exe"],cwd=path,env=env,timeout=420,check=True)
            finally:
                for name in ["qa.txt","failure.png",*(s+".png" for s in png_names)]:
                    item=path/name
                    if item.is_file():shutil.copyfile(item,O/name)
                log=(path/"qa.txt").read_text("utf-8-sig") if (path/"qa.txt").exists() else ""
                print(log,flush=True)
            if "ERROR" in log or log.count("COMPLETE")!=turn:
                raise RuntimeError("UI QA did not complete. Inspect out/win112/qa.txt")
        for name in png_names:
            with (path/(name+".png")).open("rb") as f:
                dimensions=struct.unpack(">II",f.read(24)[16:])
            if dimensions!=(1280,800):
                raise RuntimeError(f"Unexpected image size: {name} {dimensions}")

if __name__=="__main__":
    run()
