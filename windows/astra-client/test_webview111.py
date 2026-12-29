"""Compile an isolated WebView2 runner from the client partial classes. No existing profile."""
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
            string[][] inputs=wire.Deserialize<string[][]>(File.ReadAllText("cases.json"));
            foreach(var input in inputs){
                string state="VERIFIED",message="";
                var timer=System.Diagnostics.Stopwatch.StartNew();
                try{message=await Execute111(input[0],input[1],browserGeneration);}
                catch(BrowserError e){state=e.State;message=e.Message;}
                catch(Exception e){state="ERROR";message=e.GetType().Name+" "+e.Message;}
                bool passed=state==(input.Length>2?input[2]:"VERIFIED");
                File.AppendAllText("results.jsonl",wire.Serialize(new {action=input[0],arg=input[1],state=state,message=message,passed=passed,ms=timer.ElapsedMilliseconds})+"\n");
                if(input[0]=="bottom")Size=new System.Drawing.Size(1430,850);
            }
            File.WriteAllText("version.txt",environment.BrowserVersionString);
        }catch(Exception e){Console.WriteLine(e);Environment.ExitCode=1;}
        Close();
    }
    internal static void StartProbe(){Probe();}
}
class Runner{[STAThread]static void Main(){ChatWindow.StartProbe();}}
"""
def run_wv(public=False):
    mode="public" if public else "local"
    base=SRC/"out/win110/release"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp=Path(tmp)
        for f in ("Microsoft.Web.WebView2.Core.dll","Microsoft.Web.WebView2.WinForms.dll","WebView2Loader.dll"):
            shutil.copyfile(base/f,tmp/f)
        (tmp/"web").mkdir()
        (tmp/"fixture").mkdir()
        (tmp/"web/index.html").write_text("<html><body>Astra UI test</body></html>")
        shutil.copyfile(SRC/"web/intent_dom.js",tmp/"web/intent_dom.js")
        for f in ("index.html","result.html","search.html"):
            (tmp/"fixture"/f).write_text(HTML.replace('href="/result"','href="/result.html"'),"utf8")
        (tmp/"Runner.cs").write_text(HARNESS,"utf8")
        for f in (SRC/"out/win110/src").glob("*.cs"):
            code=f.read_text("utf8")
            if f.name=="ChatWindow.cs":
                code=code.replace("var core = tab.CoreWebView2;",'var core = tab.CoreWebView2;core.SetVirtualHostNameToFolderMapping("astra-fixture.test",Path.Combine(Root,"fixture"),CoreWebView2HostResourceAccessKind.Deny);')
            (tmp/f.name).write_text(code,"utf8")
        code=(SRC/"BrowserCommands.cs").read_text("utf8")
        if not public:
            code=code.replace("https://www.google.com/search?q=","https://astra-fixture.test/search.html?q=")
        (tmp/"BrowserCommands.cs").write_text(code,"utf8")
        (tmp/"cases.json").write_text(json.dumps(PUBLIC if public else CASES).replace('"PAGE"','"https://astra-fixture.test/index.html"'),"utf8")
        d=Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319"
        refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
        refs+=[str(d/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
        refs+=[str(tmp/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
        args=[d/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/main:Runner","/target:exe","/out:"+str(tmp/"Runner.exe"),*["/r:"+n+".dll" for n in refs],SRC/"Client.cs",*tmp.glob("*.cs")]
        subprocess.run(args,cwd=tmp,check=True)
        subprocess.run([tmp/"Runner.exe"],cwd=tmp,timeout=175,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        results=[json.loads(line) for line in (tmp/"results.jsonl").read_text("utf8").splitlines()]
        (OUT/f"webview-{mode}.json").write_text(json.dumps(dict(browser="WebView2",mode=mode,version=(tmp/"version.txt").read_text("utf8"),cases=results),ensure_ascii=False,indent=2),"utf8")
        for r in results:
            if not r["passed"]:print(r)
        print("WebView2",mode,sum(r["passed"] for r in results),len(results))
        return all(r["passed"] for r in results)

if __name__=="__main__":
    sys.exit(0 if run_wv("--public" in sys.argv) else 1)
