"""Disposable WinForms/WebView2 UI QA on the staged RC12.1 client. Run with python -B -X utf8 verify1221.py."""
import json, hashlib, os, shutil, struct, subprocess, tempfile
from pathlib import Path

C=Path(__file__).resolve().parent
O=C/"out/win1221"
base=C/"out/win1221/release"
D=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")
src=C/"out/win110/src"
sources=["AstraDesk.cs","ChatWindow.cs","DesktopShot.cs","Programs.cs","VisualActions.cs","WindowControl.cs"]
png_names="consent offer choose sound ready tour tour-next tour-3 tour-4 tour-5 home chat history planner memory browser models cloud tools settings recognition nova access live restart".split()
hooks=r"""
(()=>{
 const issues=[];
 window.__qa={issues,played:[],ended:0};
 function problem(x){issues.push(String(x).split('\n')[0].replace(/[a-z]:[\\/][^"']*/ig,'<local>').slice(0,320))}
 addEventListener("error",e=>{if(e.message)problem(e.message+" ["+(e.filename||"").split('/').pop()+":"+e.lineno+":"+e.colno+"]")});
 addEventListener("unhandledrejection",e=>problem("promise: "+(e.reason?.message||e.reason)));
 if(self!==top)return;
 // Isolate automated frames from accidental physical interaction. Do not
 // block the close button, alter the product or filter browser-page events.
 for(const type of ["click","pointerdown","keydown","beforeinput","paste"])
   addEventListener(type,e=>{if(e.isTrusted&&!e.target?.closest?.("[data-native=close]")){e.preventDefault();e.stopImmediatePropagation()}},true);
 window.__qa.flash=[];
 const sample=()=>{
   for (const id of ["consent118","home","modelDialog"]) {
    if(document.getElementById(id)?.getClientRects().length&&!__qa.flash.includes(id))__qa.flash.push(id);
   }
   if(!window.__qa.endFrameCheck)requestAnimationFrame(sample)
 };
 requestAnimationFrame(sample);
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
        Log112("SCENE "+await qaCore.ExecuteScriptAsync("(()=>{const f=document.querySelector('#avatar iframe'),w=f?.contentWindow;return [document.querySelector('#chat')?.className,w?.document?.querySelector('#stage')?.className,w?.AstraOverlay?.station,!!w?.AstraOverlay?.loadError,f&&getComputedStyle(f).visibility]})()"));
        Log112("STATE "+await qaCore.ExecuteScriptAsync("[document.readyState,window.__qa,typeof talking!='undefined'&&talking,document.getElementById('speechStatus')?.innerText,document.getElementById('status')?.innerText,document.getElementById('phase')?.innerText,typeof pending!=='undefined'&&pending.size,window.Shell112?.view,document.getElementById('tourCount')?.innerText]"));
        throw new Exception("Timeout: "+condition);
    }
    async System.Threading.Tasks.Task Run112(string code){
        var status=await qaCore.ExecuteScriptAsync("(()=>{try{"+code+";return true}catch(e){return String(e.message)}})()");
        if(status!="true")throw new Exception("JS command: "+status);
    }
    async System.Threading.Tasks.Task Scene113(){
        // Check the product's first-render signal and the actual canvas. Neither a portrait
        // fallback nor the transparent loading layer counts as a successful screenshot.
        await Wait112(@"(()=>{
          const f=$('avatar').querySelector('iframe'),w=f?.contentWindow,doc=w?.document,s=doc?.getElementById('stage'),c=s?.querySelector('canvas');
          const live=$('chat').classList.contains('live112')&&w?.AstraOverlay?.station==='AstraStudio';
          const rect=f?.getBoundingClientRect();
          return live && !w.AstraOverlay.loadError && s && !s.matches('.astra-loading,.portrait,[aria-busy=true]') &&
            c && c.width>32 && c.height>32 && w.getComputedStyle(c).visibility==='visible' && c.getBoundingClientRect().width>32 &&
            rect.width>32 && rect.height>32 && rect.left<innerWidth && rect.top<innerHeight && rect.right>0 && rect.bottom>0 &&
            [f,$('avatar')].every(e=>{const style=getComputedStyle(e);return style.display!=='none'&&style.visibility==='visible'&&Number(style.opacity)>0});
        })()",95);
    }
    async System.Threading.Tasks.Task Shot112(string name){
        if(WindowState!=FormWindowState.Normal||chat.Width!=1280||chat.Height!=800){
            WindowState=FormWindowState.Normal;
            ClientSize=new Size(1280+Padding.Horizontal,800+Padding.Vertical);
            chat.ZoomFactor=1;
            await System.Threading.Tasks.Task.Delay(300);
            if(chat.Width!=1280||chat.Height!=800)
                ClientSize=new Size(ClientSize.Width+1280-chat.Width,ClientSize.Height+800-chat.Height);
            await Wait112("innerWidth===1280&&innerHeight===800");
        }

        if(name!="consent")await Scene113();
        await System.Threading.Tasks.Task.Delay(460);
        await Errors112();
        var dims=await qaCore.ExecuteScriptAsync(name=="consent"?"[innerWidth,innerHeight,document.documentElement.scrollWidth,'gate']":"(()=>{const f=$('avatar').querySelector('iframe'),c=f.contentWindow.document.querySelector('#stage canvas');return [innerWidth,innerHeight,document.documentElement.scrollWidth,Shell112.view,'WebGL',c.width,c.height,listening]})()");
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
        Text="Astra OS · QA · Тестовый профиль · не вводите ключи";

        bool second=File.Exists("again");
        try{
            Log112(second?"START restart":"START first launch");
            var initTimer=Stopwatch.StartNew();
            for(int i=0;i<1400&&chat.CoreWebView2==null;i++)await System.Threading.Tasks.Task.Delay(100);
            Log112("controller wait ms "+initTimer.ElapsedMilliseconds);
            qaCore=chat.CoreWebView2;
            Log112("controller "+(qaCore!=null));
            if(qaCore==null)throw new Exception("WebView2 initialization");
            if(!second){
                qaStage="first access";
                await Wait112("document.getElementById('consent118')&&!$('consent118').hidden&&!$('allow118').disabled",90);
                await Wait112("!$('allow118').checked&&$('accept118').disabled&&!full&&!active");
                await Wait112("document.querySelector('#avatar iframe')?.contentWindow?.AstraOverlay?.station==='AstraStudio'&&document.querySelector('#avatar iframe').contentDocument.querySelector('#stage canvas')?.width>32",65);
                await Shot112("consent");
                await Run112("$('allow118').click();$('accept118').click()");
            }
            await Wait112("window.__qa&&active&&config.mode==='commands'&&!$('chat').hidden&&window.Shell112&&window.AstraTour&&listening==='off'",65);
            await Run112("__qa.endFrameCheck=true");
            if(second){
                await Wait112("!__qa.flash.length&&!full&&config.access118.accepted&&!config.access118.pc");
                Log112("PASS restart frame check, no consent or picker, explicit PC revocation kept");
            }else await Wait112("__qa.flash.join(',')==='consent118'");
            Log112("commands ready ms "+initTimer.ElapsedMilliseconds);
            WindowState=FormWindowState.Normal;
            // The frameless shell reserves a DPI-scaled resize rim on every side.
            ClientSize=new Size(1280+Padding.Horizontal,800+Padding.Vertical);
            chat.ZoomFactor=1;
            await System.Threading.Tasks.Task.Delay(250);
            if(chat.Width!=1280||chat.Height!=800)
                ClientSize=new Size(ClientSize.Width+1280-chat.Width,ClientSize.Height+800-chat.Height);
            await Wait112("innerWidth===1280&&innerHeight===800");
            Log112("WebView2 "+environment.BrowserVersionString+" chat "+chat.Width+"x"+chat.Height);
            qaStage="default live scene";
            await Scene113();
            Log112("ready with 3D from Shown ms "+initTimer.ElapsedMilliseconds);
            if(!second){
                qaStage="welcome";
                await Wait112("$('tour112').open&&$('tour112').dataset.slide==='1'&&!$('name113').value&&!astraDisplayName()&&astraInternetAllowed()&&full&&!config.wake?.auto");
                await Shot112("offer");
                await Run112("$('name113').value='Алекс';$('startGuide').click()");
                await Wait112("$('tour112').dataset.slide==='2'&&astraDisplayName()==='Алекс'&&$('internet113').checked&&$('hardware113').textContent.length>0&&!$('hardware113').textContent.startsWith('Ищу')",90);
                await Shot112("choose");
                // Toggle and revoke the checkbox without starting network actions.
                await Run112("$('internet113').click()");
                await Wait112("!astraInternetAllowed()&&!$('allowInternet113').checked");
                await Run112("$('later113').click()");
                await Wait112("$('tour112').dataset.slide==='3'&&!astraInternetAllowed()&&!$('auto113').checked&&listening==='off'&&($('device113').options.length===0||!$('device113').disabled)");
                await Shot112("sound");
                await Run112("$('startGuide').click()");
                await Wait112("$('tour112').dataset.slide==='4'&&listening==='off'&&!config.wake?.auto");
                await Shot112("ready");
                Log112("PASS 4 welcome steps, name, local commands without keys, research opt-in and revoke, microphone off");
                qaStage="tour";
                await Run112("$('startGuide').click()");
                await Wait112("AstraTour.active&&!$('tour112').open&&$('tourCard112').dataset.step==='1'&&Shell112.view==='chat'&&__qa.played.some(p=>p[0]&&Math.abs(p[1]-.91)<.001)&&$('send').classList.contains('tourFocus')",90);
                await Shot112("tour");
                await Run112("$('tourNext').click()");
                await Wait112("$('tourCard112').dataset.step==='2'&&Shell112.view==='chat'&&$('micBadge112').classList.contains('tourFocus')&&$('micBadge112').getBoundingClientRect().width>80&&$('micBadge112').textContent.includes('Голосовой режим')&&$('mic').getBoundingClientRect().width>0&&!$('try113').hidden&&listening==='off'&&!$('tourPrev').disabled");
                await Shot112("tour-next");
                await Run112("$('tourPrev').click()");
                await Wait112("$('tourCard112').dataset.step==='1'&&AstraTour.active");
                string[] tabs={"chat","chat","browser","models","planner"};
                for(int n=2;n<=5;n++){
                    qaStage="tour "+n;
                    await Run112("__qa.played=[];$('tourNext').click()");
                    await Wait112("AstraTour.active&&$('tourCard112').dataset.step==='"+n+"'&&Shell112.view==='"+tabs[n-1]+"'&&__qa.played.some(p=>p[0]&&Math.abs(p[1]-.91)<.001)&&listening==='off'",85);
                    if(n>2)await Shot112("tour-"+n);
                }
                await Run112("if(!talking)$('tourPause').click()");
                await Wait112("talking");
                await Run112("$('tourPause').click()");
                await Wait112("!talking&&$('tourPause').getAttribute('aria-pressed')==='true'");
                await Run112("$('tourNext').click()");
                await Wait112("!AstraTour.active&&!talking&&listening==='off'&&!$('chat').inert&&Shell112.view==='chat'");
                Log112("PASS five narrated stages, back, pause, return to chat");
                qaStage="manual replay and cancel";
                await Tab112("prefs112","settings");
                await Run112("$('again112').click()");
                await Wait112("$('tour112').open&&$('name113').value==='Алекс'");
                await Run112("$('startGuide').click();$('later113').click()");
                await Wait112("$('tour112').dataset.slide==='3'&&($('device113').options.length===0||!$('device113').disabled)");
                await Run112("$('startGuide').click()");
                await Wait112("$('tour112').dataset.slide==='4'");
                await Run112("$('startGuide').click()");
                await Wait112("!$('tour112').open&&AstraTour.active&&talking");
                await Run112("$('tourStop').click()");
                await Wait112("!talking&&!AstraTour.active&&listening==='off'&&!$('chat').inert");
                await Tab112("prefs112","settings");
                await Run112("$('again112').click()");
                await Wait112("$('tour112').open");
                await Run112("$('skipGuide').click()");
                await Wait112("!$('tour112').open&&!AstraTour.active&&listening==='off'");
                Log112("PASS manual replay, stop and skip");
                await Tab112("talk112","chat");
                await Wait112("$('quick112')&&$('messages').innerText.includes('Алекс')");
                await System.Threading.Tasks.Task.Delay(1600);
                await Shot112("home");
                await Run112("$('modelChoice112').click()");
                await Wait112("Shell112.view==='models'&&!$('chooseLocal112').hidden");
                await Tab112("talk112","chat");
                qaStage="chat command";
                await Run112("$('voice').click()");
                await Wait112("!$('voice').checked&&!config.speech.enabled");
                await Run112("$('draft').value='4 + 3';$('send').requestSubmit()");
                await Wait112("!working&&sessions[0]?.messages.at(-1)?.text==='7'&&$('messages').textContent.includes('7')");
                await Shot112("chat");
                qaStage="history and second session";
                await Run112("$('new').click()");
                await Wait112("!sid&&$('empty')?.innerText.includes('Алекс')");
                await Run112("$('draft').value='5 + 6';$('send').requestSubmit()");
                await Wait112("!working&&sessions.length===2&&sessions[0].messages.at(-1)?.text==='11'&&$('messages').innerText.includes('11')");
                await Run112("$('recents112').click()");
                await Wait112("!$('recentBox').hidden&&$('history').querySelectorAll('button').length===2");
                await Shot112("history");
                await Run112("$('history').querySelectorAll('button')[1].click()");
                await Wait112("sid===sessions[1].id&&$('messages').textContent.includes('4 + 3')&&$('messages').textContent.includes('7')");
                Log112("PASS second conversation and reopening first history item");
                await Tab112("web","browser");
                await Wait112("web&&$('browserView').querySelector('input')&&!$('browserHome').hidden&&getComputedStyle($('browserHome')).backgroundImage.includes('orbit.png')");
                await Wait112("$('browserView').getBoundingClientRect().height>300");
                await Shot112("browser");
                qaStage="typed chat to WebView2 dialog";
                await Run112("$('draft').value='Открой браузер';$('send').requestSubmit()");
                await Wait112("!browserBusy111&&lastTask113?.state==='VERIFIED'&&lastTask113.steps[0].action==='open'");
                var instance=page.CoreWebView2;
                instance.SetVirtualHostNameToFolderMapping("dialog.example.org",Path.Combine(Root,"fixture119"),CoreWebView2HostResourceAccessKind.DenyCors);
                instance.Navigate("https://dialog.example.org/index.html");
                for(int n=0;n<100;n++){
                    if("true"==await instance.ExecuteScriptAsync("!!document.querySelector('#scroll119')"))break;
                    await System.Threading.Tasks.Task.Delay(100);
                }
                await Run112("$('talk112').click();$('draft').value='прокрути вкладку ниже';$('send').requestSubmit()");
                await Wait112("!browserBusy111&&lastTask113?.state==='VERIFIED'&&lastTask113.steps[0].action==='down'&&web");
                if("true"!=await instance.ExecuteScriptAsync("scroll119.scrollTop>0 && scrollY===0"))throw new Exception("inner scroll not confirmed");
                await Run112("$('talk112').click();$('draft').value='Нажми на кнопку «принять всё»';$('send').requestSubmit()");
                await Wait112("!browserBusy111&&lastTask113?.state==='VERIFIED'&&lastTask113.steps[0].action==='click'&&web");
                if("true"!=await instance.ExecuteScriptAsync("document.body.dataset.clicked==='accept' && document.body.dataset.count==='1'"))throw new Exception("wrong button");
                Log112("PASS typed chat -> router -> real WebView2, inner modal scrolled, same-color accept clicked once, isolated local fixture");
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
                await Shot112("cloud");
                await Tab112("more112","tools");
                await Wait112("$('toolGrid').children.length>=6");
                await Shot112("tools");
                await Tab112("prefs112","settings");
                await Wait112("$('speaker112').value==='kseniya'&&!$('wake112').checked&&listening==='off'&&!config.wake?.auto");
                Log112("Microphone choices "+await qaCore.ExecuteScriptAsync("$('device112').options.length"));
                await Shot112("settings");
                await Run112("$('asr114').click()");
                await Wait112("$('asrDialog114').open && $('asr-giga') && $('asr-base') && $('asr-small') && !$('asr-base').disabled && listening==='off'");
                await Shot112("recognition");
                await Run112("$('asrDialog114').close()");
                Log112("PASS recognition choices, microphone remains off");
                await Run112("$('appearance113').click();$('look-theme').value='nova';$('look-theme').dispatchEvent(new Event('input'));$('design113').close()");
                await Wait112("document.body.dataset.theme==='nova'");
                await Shot112("nova");
                await Run112("$('look-theme').value='aurora';$('look-theme').dispatchEvent(new Event('input'));$('look-glow').value='92';$('look-glow').dispatchEvent(new Event('input'))");
                await Wait112("document.body.dataset.theme==='aurora'");
                Log112("PASS Nova Dark, Aurora, glow");
                await Run112("$('permission112').click()");
                await Wait112("!$('control112').hidden&&!$('allowInternet113').checked&&full");
                await Run112("$('access').click()");
                await Wait112("!full&&!astraInternetAllowed()");
                await Shot112("access");
                await Run112("$('audio112').click()");
                await Wait112("!$('listen112').hidden&&$('speaker112').value==='kseniya'");
                qaStage="voice playback";
                await Run112("if(!$('voice').checked)$('voice').click()");
                await Wait112("$('voice').checked&&config.speech.enabled");
                await Run112("__qa.played=[];__qa.ended=0;$('sample112').click()");
                await Wait112("__qa.played.some(p=>p[0]&&Math.abs(p[1]-1.16)<.001)&&__qa.ended>0&&!talking",110);
                await Run112("$('speechSettings').click()");
                await Wait112("$('speechDialog').open&&$('pace').value==='1.16'");
                await Run112("$('pace').value='1.08';$('pace').dispatchEvent(new Event('change'))");
                await Wait112("config.speech.rate===1.08");
                await Run112("$('closeSpeech').click()");
                Log112("PASS voice playback and speed, microphone off");
                await Tab112("talk112","chat");
                qaStage="3D visibility switch";
                await Scene113();
                await Run112("$('scene112').click()");
                await Wait112("!$('chat').classList.contains('live112')&&$('scene112').getAttribute('aria-pressed')==='false'");
                await Run112("$('scene112').click()");
                await Wait112("$('scene112').getAttribute('aria-pressed')==='true'");
                await Shot112("live");
                Log112("PASS default live scene, off, on and first-render check");
                File.WriteAllText("again","1");
            }else{
                qaStage="restart";
                await System.Threading.Tasks.Task.Delay(1700);
                await Wait112("!$('tour112')?.open&&!AstraTour.active&&config.speech.rate===1.08&&listening==='off'&&!config.wake?.auto&&astraDisplayName()==='Алекс'&&!astraInternetAllowed()&&sessions.length===2&&['7','11'].every(v=>sessions.some(s=>s.messages.at(-1).text===v))");
                await Wait112("document.body.dataset.theme==='aurora'&&$('look-glow').value==='92'");
                Log112("PASS persisted theme and glow setting");
                await Shot112("restart");
                await Run112("$('new').click()");
                await Wait112("$('empty')?.innerText.includes('Алекс')&&!$('tour112').open&&listening==='off'");
                await Tab112("memory","memory");
                await Wait112("$('records112').textContent.includes('прогулки по Праге')");
                await Tab112("plan112","planner");
                await Wait112("document.querySelector('.pl-done')?.textContent.includes('Подготовить маршрут')");
                Log112("PASS second launch, persisted display name, no unsolicited tour, no microphone, research disabled, live scene, note, task, speech rate, both conversations");
            }
            await Wait112("listening==='off'&&!full&&!config.wake?.auto&&!astraInternetAllowed()&&!AstraTour.active");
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
    assert (base/"version.txt").read_text().strip()=="1.1.1-rc12.1"
    assert (base/"web/shell112.js").is_file()
    with tempfile.TemporaryDirectory(dir=O,ignore_cleanup_errors=True,prefix="ui122-") as tmp:
        path=Path(tmp)
        # Read-only links for runtime and app assets. All mutable output is in this temp root.
        def link_or_copy(a,b):
            source=Path(a)
            if source.is_symlink() or source.suffix.lower() in (".dpapi",".bak",".lnk",".sqlite3",".env"):
                raise RuntimeError("Unexpected QA release payload: "+source.name)
            constant=source.relative_to(base).parts[0] in ("web","speech","speech-libs","runtime","engine","vision","tools","vosk-model-small-ru-0.22","PIL")
            if constant or source.suffix.lower() in (".exe",".dll",".pyd",".glb",".pt",".bin",".zip"):
                os.link(a,b)
                return b
            return shutil.copyfile(a,b)
        shutil.copytree(base,path,dirs_exist_ok=True,copy_function=link_or_copy,
                        ignore=shutil.ignore_patterns("__pycache__","*.pyc","*.log","*.tmp","*.cs","QA.exe"))
        # Generated host, QA log and screenshots are never hard-linked to stage.
        for filename in ["qa.txt","again","failure.png",*(s+".png" for s in png_names)]:
            if (path/filename).exists():
                raise RuntimeError("Refusing to overwrite staged file: "+filename)
        (path/"fixture119").mkdir()
        (path/"fixture119/index.html").write_text("""<!doctype html><meta charset=utf-8><title>QA Windows</title>
<style>button{margin:8px;padding:12px;background:#2156c0;color:white}#scroll119{height:200px;overflow:auto}</style>
<div role=dialog aria-modal=true><div id=scroll119><p style="height:600px">Выбор файлов cookie на тестовой странице</p>
<button onclick="finish('reject')">Отклонить все</button><button onclick="finish('accept')"><span>Принять все</span></button></div></div>
<script>let count=0;function finish(name){document.body.dataset.clicked=name;document.body.dataset.count=String(++count);document.querySelector('[role=dialog]').remove()}</script>""","utf8")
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
            ('if(cmd=="mic"){if(microphone118)Listen();return true;}','if(cmd=="mic"){File.AppendAllText("qa.txt","ERROR native microphone\\n");return true;}'))
        (path/"Client.cs").write_text(cs.rstrip()[:-1]+body,"utf8")
        args=[D/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe",
              "/win32icon:"+str(C/"Astra.ico"),"/out:"+str(path/"QA.exe")]
        refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
        refs+=[str(D/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
        refs+=[str(path/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
        args.extend("/r:"+s+".dll" for s in refs)
        args.extend([path/"Client.cs",C/"BrowserCommands.cs",C/"Remote113.cs"])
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
        scratch=profile/"tmp"
        scratch.mkdir()
        env=dict(os.environ,LOCALAPPDATA=str(profile),USERPROFILE=str(profile),APPDATA=str(profile),
                 TMP=str(scratch),TEMP=str(scratch),TMPDIR=str(scratch),HOME=str(profile),PYTHONDONTWRITEBYTECODE="1",
                 WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--disable-background-timer-throttling --disable-renderer-backgrounding --force-device-scale-factor=1 --mute-audio --autoplay-policy=no-user-gesture-required")
        env.pop("WEBVIEW2_USER_DATA_FOLDER",None)
        subprocess.run(args,cwd=path,env=env,check=True)
        for turn in (1,2):
            if turn==2:
                # Let the previous WebView processes flush their user-data directory.
                import time
                time.sleep(6)
            try:
                subprocess.run([path/"QA.exe"],cwd=path,env=env,timeout=680,check=True)
            finally:
                for name in ["qa.txt","failure.png",*(s+".png" for s in png_names)]:
                    item=path/name
                    if item.is_file() and (name.endswith(".txt") or turn==1 or name in ("restart.png","failure.png")):
                        shutil.copyfile(item,O/name)
                log=(path/"qa.txt").read_text("utf-8-sig") if (path/"qa.txt").exists() else ""
                print(log,flush=True)
            if "ERROR" in log or log.count("COMPLETE")!=turn:
                raise RuntimeError("UI QA did not complete. Inspect out/win1221/qa.txt")
        # WebView2 children may hold the temporary Crashpad database after the
        # main window exits. Wait for release without closing other clients.
        import time
        for _ in range(60):
            held=path/"wv/EBWebView/CrashpadMetrics.pma"
            try:
                if held.is_file():
                    held.rename(held.with_suffix(".closed"))
                break
            except PermissionError:
                time.sleep(.5)
        time.sleep(4)
        for name in png_names:
            with (path/(name+".png")).open("rb") as f:
                dimensions=struct.unpack(">II",f.read(24)[16:])
            if dimensions!=(1280,800):
                raise RuntimeError(f"Unexpected image size: {name} {dimensions}")

def visibility116():
    # A running WebGL canvas alone does not establish that the costume textures were painted.
    from PIL import Image, ImageStat
    for shot in ("home","recognition","planner","live","restart"):
        with Image.open(O/(shot+".png")) as picture:
            rgb=ImageStat.Stat(picture.crop((1065,190,1150,335)).convert("RGB")).mean
            print("portrait",shot,[int(x) for x in rgb])
            if sum(rgb)/3<68:raise RuntimeError("Dark character. Inspect "+shot+" before publication.")

def fingerprint(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def ui_inputs():
    # Fingerprint the actual tested assets. The disposable C# host is built from source.
    source=[C/n for n in ("verify1221.py","Client.cs","BrowserCommands.cs","Remote113.cs")]
    source.extend(src/n for n in sources)
    assets=[p for p in (base/"web").rglob("*") if p.is_file()]
    assets.extend([base/"version.txt",base/"client.py"])
    return {p.relative_to(C).as_posix():fingerprint(p) for p in sorted(source+assets)}

if __name__=="__main__":
    before=ui_inputs()
    receipt=O/"ui122.json"
    if receipt.resolve()!=receipt or (receipt.exists() and receipt.stat().st_nlink!=1):
        raise RuntimeError("Unsafe UI receipt")
    receipt.write_text("{}","utf8")
    run()
    visibility116()
    if ui_inputs()!=before:raise RuntimeError("Changed inputs during UI check")
    captured={name:fingerprint(O/name) for name in ["qa.txt",*(s+".png" for s in png_names)]}
    receipt.write_text(json.dumps(dict(version="1.1.1-rc12.1",inputs=before,outputs=captured),indent=2),"utf8")
