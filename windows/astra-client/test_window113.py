"""Native release smoke. Compiles temporary WebView2 and a separate browser shell."""
UI="""<!doctype html><meta charset=utf-8><header data-native=drag><button data-native=close></button><button data-native=maximize></button></header>
<link rel="stylesheet" href="app.css"><link rel="stylesheet" href="browser112.css">
<button id=apps></button><section id=browserView style="position:absolute;left:15px;top:15px;width:706px;height:680px"></section>
<div id=bar hidden><button id=closeweb></button><input id=url><button id=go></button><button id=webmic></button><button id=give></button><button id=resume hidden></button></div>
<script>
const $=id=>document.getElementById(id),host=chrome.webview,post=msg=>host.postMessage(msg);
let web=false,full=true,active=true;const adapter111=document.createElement("button"),barStatus111=document.createElement("button");barStatus111.hidden=true;
function node(t,s,a){let x=document.createElement(t);x.textContent=s;if(a)x.onclick=a;return x}
function notice(s){document.title=s}
</script><script src=icons112.js></script><script src=native112.js></script><script src=browser112.js></script>"""
from test_browser111 import *
OUT=OUT.parent/"smoke113"
OUT.mkdir(exist_ok=True)
SRC=Path(__file__).parent
HARNESS=r"""
using System;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;
internal sealed partial class ChatWindow{
    [STAThread] static void Probe(){
        Application.EnableVisualStyles();
        var app=new ChatWindow("https://astra.local/index.html",false);
        app.testProfile=Path.Combine(Root,"SmokeProfile");
        app.Shown+=async (sender,ev)=>await app.TestWV();
        Application.Run(app);
    }
    void Check(string action,bool passed){
        File.AppendAllText("results.jsonl",wire.Serialize(new {action=action,passed=passed})+"\n");
        Console.WriteLine(action+" "+passed);
    }
    async Task TestWV(){
        try{
            for(int i=0;i<200&&(chat.CoreWebView2==null||chat.CoreWebView2.Source!=origin);i++)await Task.Delay(100);
            await Task.Delay(600);
            entered=true;
            full=false;
            Window113("open");
            for(int i=0;i<320&&!Detached113;i++)await Task.Delay(50);
            Check("Separate WinForms window",Detached113&&child113.ShowInTaskbar&&Handle!=child113.Handle);
            var browser=child113;
            var shell=browser.chat.CoreWebView2;
            Check("Trusted shell",shell.Source=="https://astra.local/browser113.html"&&shell.Profile.ProfilePath.StartsWith(testProfile,StringComparison.OrdinalIgnoreCase));
            Check("Fullscreen layout",await shell.ExecuteScriptAsync("document.querySelector('#browserView').clientWidth>=innerWidth-2&&document.querySelectorAll('#browserLinks button').length===5")=="true");
            Check("Child cannot invoke client RPC",browser.ClientCommand("rpc","{}"));
            Check("Child cannot launch applications",browser.ClientCommand("program","unknown"));
            if(Environment.GetEnvironmentVariable("ASTRA_SMOKE_CAPTURE")=="1"){
                using(var output=File.Create("start.png"))await shell.CapturePreviewAsync(Microsoft.Web.WebView2.Core.CoreWebView2CapturePreviewImageFormat.Png,output);
            }
            Check("Add private-parameter-free shortcut",await shell.ExecuteScriptAsync(@"(()=>{
               document.querySelector('#browserLinks button:last-of-type').click();
               let [name,link]=document.querySelectorAll('dialog input');
               name.value='Documentation';link.value='https://example.com/doc?discard=ignored#fragment';
               document.querySelector('dialog form').requestSubmit();
               let saved=localStorage.getItem('astraBookmarks113');
               return saved.includes('example.com/doc')&&!saved.includes('discard')&&!saved.includes('fragment')
            })()")=="true");
            await Task.Delay(100);
            Check("Edit bookmark",await shell.ExecuteScriptAsync(@"(()=>{
               Browser112.bookmarks();
               document.querySelector('dialog[open] [title=Изменить]').click();
               document.querySelector('dialog[open] input').value='Edited';
               document.querySelector('dialog[open] form').requestSubmit();
               return localStorage.getItem('astraBookmarks113').includes('Edited')
            })()")=="true");
            await Task.Delay(100);
            Check("Delete bookmark",await shell.ExecuteScriptAsync(@"(()=>{
              Browser112.bookmarks();
              document.querySelector('dialog[open] [title=Удалить]').click();
              document.querySelector('dialog[open]').close();
              return localStorage.getItem('astraBookmarks113')==='[]'
            })()")=="true");
            var point=wire.Deserialize<double[]>(await shell.ExecuteScriptAsync("document.querySelector('#browserSearch input').value='https://astra-fixture.test/index.html';let p=document.querySelector('#browserSearch button').getBoundingClientRect();[p.left+p.width/2,p.top+p.height/2]"));
            foreach(var kind in new[]{"mousePressed","mouseReleased"})
                await shell.CallDevToolsProtocolMethodAsync("Input.dispatchMouseEvent",wire.Serialize(new {type=kind,x=point[0],y=point[1],button="left",clickCount=1}));
            for(int i=0;i<200&&(browser.page.CoreWebView2==null||browser.busy||!browser.page.CoreWebView2.Source.EndsWith("index.html")||!userControl);i++)await Task.Delay(100);
            Check("Manual click opens site without access",browser.requested&&browser.page.Visible&&browser.userControl&&userControl&&!full&&browser.page.CoreWebView2.Source.EndsWith("index.html"));
            Check("No host bridge on external page",!browser.page.CoreWebView2.Settings.IsWebMessageEnabled&&!browser.page.CoreWebView2.Settings.AreHostObjectsAllowed);
            var original=browser.page.CoreWebView2;
            browser.Window113("chat");
            Check("Return to chat and preserve lock",!browser.Visible&&userControl);
            Window113("open");
            Check("Window page persists",Detached113&&browser.page.CoreWebView2==original);
            full=true;SyncWindow113();
            ClientCommand("resume-control","");
            for(int i=0;i<200&&userControl;i++)await Task.Delay(50);
            Check("Explicit return",!userControl&&!browser.userControl);
            ClientCommand("rpc","{\"i\":77,\"op\":\"browser111\",\"action\":\"navigate\",\"arg\":\"https://astra-fixture.test/test.html?q=PRIVATE_TEST\",\"browser\":\"webview\"}");
            for(int i=0;i<200&&browser.browserRunning;i++)await Task.Delay(50);
            Check("RPC target is separate browser",browser.page.CoreWebView2.Source.Contains("test.html")&&page.CoreWebView2==null);
            await Task.Delay(330);
            Check("Local history omits query",await shell.ExecuteScriptAsync("localStorage.getItem('astraSites113').includes('test.html')&&!localStorage.getItem('astraSites113').includes('PRIVATE_TEST')")=="true");
            browser.ManualBrowser112("show https://astra-fixture.test/login.html");
            for(int i=0;i<200&&!userControl;i++)await Task.Delay(50);
            Check("Password causes handoff",userControl&&browser.userControl);
            ClientCommand("resume-control","");
            await Task.Delay(600);
            Check("No unlock on sensitive form",browser.userControl&&userControl);
            full=false;SyncWindow113();
            Check("Full access revocation",!browser.full);
            browser.Close();
            Check("Close only browser",child113==null&&!IsDisposed);
            File.WriteAllText("version.txt",environment.BrowserVersionString);
        }catch(Exception e){Console.WriteLine(e);Environment.ExitCode=1;}
        Close();
    }
    internal static void StartProbe(){Probe();}
}
class Runner{[STAThread]static void Main(){ChatWindow.StartProbe();}}
"""
def run_wv():
    mode="local"
    base=SRC/"out/win110/release"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp=Path(tmp)
        for f in ("Microsoft.Web.WebView2.Core.dll","Microsoft.Web.WebView2.WinForms.dll","WebView2Loader.dll"):
            shutil.copyfile(base/f,tmp/f)
        (tmp/"web").mkdir()
        (tmp/"fixture").mkdir()
        (tmp/"web/index.html").write_text(UI,"utf8")
        for item in ("native112.js","icons112.js","browser112.js","browser112.css","app.css","orbit.png","browser113.html","browser113.js"):
            shutil.copyfile(SRC/"web"/item,tmp/"web"/item)
        (tmp/"fixture/test.html").write_text("<html><body>test</body></html>")
        (tmp/"fixture/login.html").write_text('<input type="password">')
        shutil.copyfile(SRC/"web/intent_dom.js",tmp/"web/intent_dom.js")
        (tmp/"fixture/index.html").write_text("<html><title>Astra test</title><body>Browser page</body></html>","utf8")
        (tmp/"Runner.cs").write_text(HARNESS,"utf8")
        for f in (SRC/"out/win110/src").glob("*.cs"):
            code=f.read_text("utf8")
            if f.name=="ChatWindow.cs":
                code=code.replace("SendCatalog();","/* isolated catalog below */")
                code=code.replace("var core = tab.CoreWebView2;",'var core = tab.CoreWebView2;core.SetVirtualHostNameToFolderMapping("astra-fixture.test",Path.Combine(Root,"fixture"),CoreWebView2HostResourceAccessKind.Deny);')
            (tmp/f.name).write_text(code,"utf8")
        code=(SRC/"BrowserCommands.cs").read_text("utf8")
        (tmp/"BrowserCommands.cs").write_text(code,"utf8")
        d=Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319"
        refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
        refs+=[str(d/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
        refs+=[str(tmp/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
        args=[d/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/main:Runner","/target:exe","/out:"+str(tmp/"Runner.exe"),*["/r:"+n+".dll" for n in refs],SRC/"Client.cs",*tmp.glob("*.cs")]
        subprocess.run([*args,SRC/"Remote113.cs"],cwd=tmp,check=True)
        p=subprocess.run([tmp/"Runner.exe"],cwd=tmp,timeout=175,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
        if (tmp/"start.png").is_file():shutil.copyfile(tmp/"start.png",OUT/"window113.png")
        print(p.stdout.decode("utf8",errors="replace"))
        p.check_returncode()
        results=[json.loads(line) for line in (tmp/"results.jsonl").read_text("utf8").splitlines()]
        (OUT/"window113.json").write_text(json.dumps(dict(browser="WebView2",mode=mode,version=(tmp/"version.txt").read_text("utf8"),cases=results),ensure_ascii=False,indent=2),"utf8")
        for r in results:
            if not r["passed"]:print(r)
        print("WebView2",mode,sum(r["passed"] for r in results),len(results))
        return all(r["passed"] for r in results)

if __name__=="__main__":
    sys.exit(0 if run_wv() else 1)
