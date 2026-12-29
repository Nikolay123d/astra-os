"""Native release smoke. Compiles temporary WebView2 and an inert registered marker app."""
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
            try{Guard111(browserGeneration);throw new Exception("gate");}catch(BrowserError e){if(e.State!="CANCELLED")throw;}
            full=true;
            WindowState=FormWindowState.Normal;
            Size=new System.Drawing.Size(1100,720);
            await Task.Delay(350);
            Check("html frame / DPI",frame112&&Padding.Left==Rim112()&&Rim112()>0);
            Window112("maximize");await Task.Delay(250);
            var expected=Screen.FromHandle(Handle).WorkingArea;
            var actual=RectangleToScreen(ClientRectangle);
            Console.WriteLine(expected+" -> "+actual);
            Check("maximize",WindowState==FormWindowState.Maximized&&expected==actual);
            Window112("maximize");await Task.Delay(150);
            Check("restore",WindowState==FormWindowState.Normal);
            var corner=PointToScreen(new System.Drawing.Point(1,1));
            Check("system resize edge",Send112(Handle,0x84,IntPtr.Zero,(IntPtr)((corner.X&65535)|(corner.Y<<16)))==(IntPtr)13);
            Window112("minimize");await Task.Delay(150);
            Check("minimize",WindowState==FormWindowState.Minimized);
            WindowState=FormWindowState.Normal;await Task.Delay(200);
            var c=chat.CoreWebView2;
            Check("isolated profile",c.Profile.ProfilePath.StartsWith(testProfile,StringComparison.OrdinalIgnoreCase));
            apps.Clear();
            Register(apps,"Astra Test",Path.Combine(Root,"Proof.exe"));
            Register(apps,"Counter Strike 1.6",Path.Combine(Root,"Proof.exe"));
            Register(apps,"Test App",Path.Combine(Root,"Proof.exe"));
            Register(apps,"Shell",Path.Combine(Root,"cmd.exe"));
            cs16.Add("Counter Strike 1.6");gamesByName.Add("Counter Strike 1.6");
            browserProcesses["Test App"]="fixture";
            PublishCatalog();
            await Task.Delay(140);
            var p=testProfile;
            testProfile=null;
            full=false;
            ClientCommand("program","Astra Test");
            Check("full access gate",!File.Exists("launched.txt"));
            full=true;
            ClientCommand("program",Path.Combine(Root,"Proof.exe"));
            ClientCommand("program","Astra Test --arg");
            ClientCommand("program","Astra Test & Test App");
            Check("external commands and paths rejected",!File.Exists("launched.txt")&&!apps.ContainsKey("Shell"));
            await c.ExecuteScriptAsync("AstraNative.catalog('games')");
            await Task.Delay(250);
            Check("game group",await c.ExecuteScriptAsync("document.querySelector('#appCatalog section').textContent.includes('Counter Strike')&&document.querySelectorAll('#appCatalog section button').length===1")=="true");
            Check("launch from recognized phrase",await c.ExecuteScriptAsync("document.querySelector('#appCatalog').close();AstraNative.route('Привет, Астра, запусти игру КС 1.6')")=="true");
            for(int i=0;i<60&&!File.Exists("launched.txt");i++)await Task.Delay(80);
            Check("allowlisted app executed",File.Exists("launched.txt")&&File.ReadAllText("launched.txt")=="ok");
            testProfile=p;
            await c.ExecuteScriptAsync("Browser112.open(true)");
            Browser111(new System.Collections.Generic.Dictionary<string,object>{{"i",10},{"action","open"}});
            for(int i=0;i<180&&browserRunning;i++)await Task.Delay(50);
            Check("blank webview reveals start page",!browserRunning&&page.CoreWebView2!=null&&!requested&&!page.Visible&&await c.ExecuteScriptAsync("!document.getElementById('browserHome').hidden")=="true");
            full=false;
            Check("untrusted .click rejected",await c.ExecuteScriptAsync("AstraNative.manual(new Event('click'),'show')")=="false");
            Check("agent blocked without access",ClientCommand("show","https://astra-fixture.test/")&&!requested);
            Check("home browser JS",await c.ExecuteScriptAsync("full=false; Browser112.open(false);document.querySelectorAll('#browserLinks button').length===5")=="true");
            await Task.Delay(450);
            if(Environment.GetEnvironmentVariable("ASTRA_SMOKE_CAPTURE")=="1"){
                using(var output=File.Create("start.png"))await c.CapturePreviewAsync(Microsoft.Web.WebView2.Core.CoreWebView2CapturePreviewImageFormat.Png,output);
            }
            var point=wire.Deserialize<double[]>(await c.ExecuteScriptAsync("document.querySelector('#browserSearch input').value='https://astra-fixture.test/index.html';let p=document.querySelector('#browserSearch button').getBoundingClientRect();[p.left+p.width/2,p.top+p.height/2]"));
            foreach(var kind in new[]{"mousePressed","mouseReleased"})
                await c.CallDevToolsProtocolMethodAsync("Input.dispatchMouseEvent",wire.Serialize(new {type=kind,x=point[0],y=point[1],button="left",clickCount=1}));
            for(int i=0;i<120&&(page.CoreWebView2==null||busy||!page.CoreWebView2.Source.EndsWith("index.html"));i++)await Task.Delay(100);
            Check("manual open without grant",requested&&page.Visible&&userControl&&!full&&page.CoreWebView2.Source.EndsWith("index.html"));
            var v=wire.Deserialize<double[]>(await c.ExecuteScriptAsync("let box=document.getElementById('browserViewport').getBoundingClientRect(); [box.width/innerWidth,box.height/innerHeight,box.top/innerHeight,box.left/innerWidth]"));
            Check("viewport",Math.Abs(page.Width-chat.Width*v[0])<3&&Math.Abs(page.Height-chat.Height*v[1])<3&&Math.Abs(page.Top-chat.Height*v[2]-chat.Top)<4&&Math.Abs(page.Left-chat.Width*v[3]-chat.Left)<4);
            Check("no host access",!page.CoreWebView2.Settings.IsWebMessageEnabled&&!page.CoreWebView2.Settings.AreHostObjectsAllowed);
            ClientCommand("resume-control","");
            Check("resume blocked without grant",userControl);
            await c.ExecuteScriptAsync("post('hide')");
            await Task.Delay(300);Check("hide preserves handoff",userControl&&!requested&&!page.Visible);
            full=true;
            ClientCommand("manual112","show");
            await Task.Delay(200);
            ClientCommand("resume-control","");
            for(int i=0;i<200&&userControl;i++)await Task.Delay(50);
            Console.WriteLine("resume: "+userControl+" busy: "+busy+" url: "+page.CoreWebView2.Source);
            Check("resume",!userControl&&requested);
            int epoch=browserGeneration;
            await c.ExecuteScriptAsync("post('handoff')");await Task.Delay(200);
            Check("handoff cancels epoch",userControl&&epoch<browserGeneration);
            try{Guard111(epoch);Check("guard",false);}catch(BrowserError e){Check("guard",e.State=="CANCELLED");}
            ClientCommand("manual112","show https://astra-fixture.test/login.html");
            for(int i=0;i<100&&(busy||!page.CoreWebView2.Source.EndsWith("login.html"));i++)await Task.Delay(60);
            ClientCommand("resume-control","");await Task.Delay(350);
            Check("password form held",userControl);
            ClientCommand("manual112","show https://astra-fixture.test/index.html");
            for(int i=0;i<100&&(busy||!page.CoreWebView2.Source.EndsWith("index.html"));i++)await Task.Delay(60);
            ClientCommand("resume-control","");
            for(int i=0;i<200&&userControl;i++)await Task.Delay(50);
            Console.WriteLine("return: "+userControl+" busy: "+busy+" url: "+page.CoreWebView2.Source);
            Check("manual return after sign in",!userControl);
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
        for item in ("native112.js","icons112.js","browser112.js","browser112.css","app.css"):
            shutil.copyfile(SRC/"web"/item,tmp/"web"/item)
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
        (tmp/"Proof.cs").write_text('class Proof { static void Main(string[] args){System.IO.File.WriteAllText("launched.txt",args.Length==0?"ok":"failed");}}')
        subprocess.run([d/"csc.exe","/nologo","/target:winexe","/out:Proof.exe","Proof.cs"],cwd=tmp,check=True)
        p=subprocess.run([tmp/"Runner.exe"],cwd=tmp,timeout=175,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
        if (tmp/"start.png").is_file():shutil.copyfile(tmp/"start.png",OUT/"native112-browser.png")
        print(p.stdout.decode("utf8",errors="replace"))
        p.check_returncode()
        results=[json.loads(line) for line in (tmp/"results.jsonl").read_text("utf8").splitlines()]
        (OUT/"native112.json").write_text(json.dumps(dict(browser="WebView2",mode=mode,version=(tmp/"version.txt").read_text("utf8"),cases=results),ensure_ascii=False,indent=2),"utf8")
        for r in results:
            if not r["passed"]:print(r)
        print("WebView2",mode,sum(r["passed"] for r in results),len(results))
        return all(r["passed"] for r in results)

if __name__=="__main__":
    sys.exit(0 if run_wv() else 1)
