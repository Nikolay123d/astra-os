"""Exercise RC8 window guards on a private Win32 desktop. No attachment to the interactive desktop."""
import ctypes as ct
from ctypes import wintypes as w
import hashlib,json,os,secrets,shutil,subprocess,tempfile,time
from pathlib import Path
C=Path(__file__).resolve().parent
O=C/"out/win118"
D=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")
src=C/"out/win110/src"
sources=["AstraDesk.cs","ChatWindow.cs","DesktopShot.cs","Programs.cs","VisualActions.cs","WindowControl.cs"]
CS=r'''
using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Text;
using System.Windows.Forms;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Collections.Generic;
internal static class Synthetic118 {
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] static extern IntPtr GetThreadDesktop(uint id);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern bool GetUserObjectInformation(IntPtr handle,int index,StringBuilder buffer,int length,out int need);
    [STAThread] static int Main(string[] args) {
        try {
            var desktop=new StringBuilder(160);int n;
            if(args.Length<2||!GetUserObjectInformation(GetThreadDesktop(GetCurrentThreadId()),2,desktop,320,out n)||
               desktop.ToString()!=args[1]||!args[1].StartsWith("AstraPrivate118"))return 77;
            if(args[0]=="fixture") {
                var app=new Form{Text="Astra Test One",Size=new Size(220,100)};
                app.FormClosing+=(s,e)=>{if(!File.Exists("permit")){e.Cancel=true;File.WriteAllText("veto","yes");}};
                var clock=Stopwatch.StartNew();
                Form extra=null;
                var tick=new System.Windows.Forms.Timer(){Interval=35};
                tick.Tick+=(s,e)=>{
                    if(File.Exists("end")||clock.ElapsedMilliseconds>18000){
                        tick.Stop();File.WriteAllText("permit","yes");app.Close();return;
                    }
                    app.Enabled=!File.Exists("disable")||File.Exists("enable");
                    if(File.Exists("add")&&!File.Exists("remove")&&extra==null){
                        extra=new Form{Text="Astra Test Two",Size=new Size(210,90)};extra.Show();
                    }
                    if(File.Exists("remove")&&extra!=null){extra.Close();extra=null;}
                };
                tick.Start();Application.Run(app);return 0;
            }
            if(args[0]=="probe"&&args.Length==3)return ChatWindow.Probe118(int.Parse(args[2]));
        } catch(Exception e) {File.WriteAllText("status","exception "+e.GetType().Name);}
        return 81;
    }
}
internal sealed partial class ChatWindow {
    [DllImport("user32.dll",EntryPoint="IsWindowEnabled")] static extern bool Ready118(IntPtr handle);
    static bool CurrentTarget118(TargetWindow target,string path){
        using(var proc=Process.GetProcessById(target.Id)){
            var handle=proc.MainWindowHandle;
            bool main=handle==target.Handle;
            bool alive=proc.StartTime.Ticks==target.Birth;
            bool current=target.Current();
            bool enabled=Ready118(target.Handle);
            bool app=AppWindow118(target,path);
            if(!main){
                int id;GetWindowThreadProcessId(handle,out id);
                var cls=new StringBuilder(160);
                if(id==target.Id)GetClassName(handle,cls,cls.Capacity);
                string allowedClass=System.Text.RegularExpressions.Regex.Replace(cls.ToString(),@"[^A-Za-z0-9._ -]","_");
                File.AppendAllText("diag","owned="+(id==target.Id)+" class="+allowedClass+" visible="+IsWindowVisible(handle)+" titleLength="+(id==target.Id?TitleOf(handle).Length:0)+"\n");
            }
            File.AppendAllText("diag","main="+main+" empty="+(handle==IntPtr.Zero)+" alive="+alive+" current="+current+" enabled="+enabled+" app="+app+"\n");
            // Record the OS hint for diagnostics only. The actual close request
            // must still succeed, reach the fixture and honor the window veto.
            return alive&&current&&enabled&&app;
        }
    }
    static void Check118(string name,bool valid){
        File.AppendAllText("events",name+" "+(valid?"OK":"FAIL")+"\n");
        if(!valid)throw new InvalidOperationException();
    }
    static bool Wait118(Func<bool> done){
        var sw=Stopwatch.StartNew();
        do { if(done())return true; Thread.Sleep(35);} while(sw.ElapsedMilliseconds<2500);
        return false;
    }
    public static int Probe118(int pid){
        string path=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"SyntheticWindow118.exe");
        string stem=Path.GetFileNameWithoutExtension(path);
        Func<List<TargetWindow>> windows=()=>WindowsFor(stem).Where(w=>w.Id==pid).ToList();
        Func<List<TargetWindow>> matches=()=>windows().Where(w=>AppWindow118(w,path)).ToList();
        Check118("fixture_visible",Wait118(()=>matches().Count==1));
        Thread.Sleep(250);
        var target=matches().Single();
        Check118("identity",target.Id==pid&&target.Title=="Astra Test One"&&target.Current());
        Check118("wrong_path_denied",!RequestClose118(target,path+".wrong")&&target.Current());
        var birth=target.Birth;target.Birth++;
        Check118("stale_pid_denied",!RequestClose118(target,path));target.Birth=birth;
        File.WriteAllText("disable","yes");
        Check118("disabled_denied",Wait118(()=>!Ready118(target.Handle))&&!RequestClose118(target,path));
        File.WriteAllText("enable","yes");
        Check118("before_veto",Wait118(()=>CurrentTarget118(target,path))&&!File.Exists("veto"));
        Check118("close_request",RequestClose118(target,path));
        Check118("veto_keeps_window",Wait118(()=>File.Exists("veto"))&&target.Current()&&matches().Count==1);
        File.WriteAllText("add","yes");
        Check118("two_top_level_windows",Wait118(()=>windows().Count==2));
        var pair=matches();
        Check118("multiple_detected",pair.Count==2&&pair.All(w=>w.Id==pid&&w.Current()));
        Thread.Sleep(200);
        var secondary=pair.Single(w=>w.Title=="Astra Test Two");
        Check118("primary_denied_when_multiple",!RequestClose118(target,path));
        Check118("secondary_denied",!RequestClose118(secondary,path));
        Thread.Sleep(120);
        Check118("both_still_open",matches().Count==2);
        File.WriteAllText("remove","yes");
        Check118("single_again",Wait118(()=>matches().Count==1)&&target.Current());
        Thread.Sleep(200);
        var settle=Stopwatch.StartNew();
        bool ready=Wait118(()=>CurrentTarget118(target,path));
        File.WriteAllText("settle",settle.ElapsedMilliseconds.ToString());
        Check118("target_current_after_secondary_close",ready);
        File.WriteAllText("permit","yes");
        Check118("close_retry",RequestClose118(target,path));
        Check118("verified_gone",Wait118(()=>windows().Count==0)&&!target.Current());
        Check118("replay_denied",!RequestClose118(target,path));
        return 0;
    }
}
'''
class Startup(ct.Structure):
    _fields_=[("cb",w.DWORD),("reserved",w.LPWSTR),("lpDesktop",w.LPWSTR),("title",w.LPWSTR),
              *[(k,w.DWORD) for k in ("x","y","cx","cy","charsX","charsY","fill","flags")],
              ("show",w.WORD),("n",w.WORD),("data",ct.c_void_p),("stdin",w.HANDLE),("stdout",w.HANDLE),("stderr",w.HANDLE)]
class Process(ct.Structure):
    _fields_=[("process",w.HANDLE),("thread",w.HANDLE),("pid",w.DWORD),("tid",w.DWORD)]

def win(lib,name,args,result=w.BOOL):
    fn=getattr(lib,name)
    fn.argtypes=args;fn.restype=result
    return fn
user=ct.WinDLL("user32",use_last_error=True)
kernel=ct.WinDLL("kernel32",use_last_error=True)
make=win(user,"CreateDesktopW",[w.LPCWSTR,w.LPCWSTR,ct.c_void_p,w.DWORD,w.DWORD,ct.c_void_p],w.HANDLE)
close_desktop=win(user,"CloseDesktop",[w.HANDLE])
spawn=win(kernel,"CreateProcessW",[w.LPCWSTR,w.LPWSTR,ct.c_void_p,ct.c_void_p,w.BOOL,w.DWORD,ct.c_void_p,
                                w.LPCWSTR,ct.POINTER(Startup),ct.POINTER(Process)])
wait=win(kernel,"WaitForSingleObject",[w.HANDLE,w.DWORD],w.DWORD)
exit_code=win(kernel,"GetExitCodeProcess",[w.HANDLE,ct.POINTER(w.DWORD)])
close=win(kernel,"CloseHandle",[w.HANDLE])
report={"scope":"Dedicated temporary desktop, single synthetic process with one or two WinForms windows; no user programs or WebView.",
        "ok":False,"cases":[],"hashes":{}}

def check(ok):
    if not ok:raise OSError(ct.get_last_error())

def probe(folder,exe):
    name="AstraPrivate118"+secrets.token_hex(8)
    desktop=make(name,None,None,0,0xC7,None)
    check(desktop)
    children=[]
    def launch(*args):
        data=Startup();data.cb=ct.sizeof(Startup);data.lpDesktop=name
        proc=Process()
        program=folder/"SyntheticWindow118.exe" if args[0]=="fixture" else exe
        cmd=ct.create_unicode_buffer(subprocess.list2cmdline([str(program),args[0],name,*args[1:]]))
        check(spawn(str(program),cmd,None,None,False,0x08000000,None,str(folder),ct.byref(data),ct.byref(proc)))
        children.append(proc)
        close(proc.thread)
        return proc
    def code(proc,ms):
        if wait(proc.process,ms)!=0:raise TimeoutError()
        status=w.DWORD();check(exit_code(proc.process,ct.byref(status)))
        return status.value
    try:
        fixture=launch("fixture")
        test=launch("probe",str(fixture.pid))
        report["probe"]=code(test,17000)
    finally:
        (folder/"end").touch()
        for i,p in enumerate(children):
            try:
                status=code(p,4000)
                if not i:report["fixture"]=status
            finally:close(p.process)
        check(close_desktop(desktop))
    if (folder/"status").is_file():report["reason"]=(folder/"status").read_text("utf8")
    if (folder/"diag").is_file():report["conditions"]=list(dict.fromkeys((folder/"diag").read_text("utf8").splitlines()))
    if (folder/"events").is_file():
        for row in (folder/"events").read_text("utf-8-sig").splitlines():
            case,status=row.split()
            report["cases"].append({"case":case,"passed":status=="OK"})
    if (folder/"settle").exists():report["main_wait_ms"]=int((folder/"settle").read_text("utf8"))
    report["ok"]=report.get("fixture")==report.get("probe")==0 and len(report["cases"])==18 and all(t["passed"] for t in report["cases"])

def run():
    O.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=O) as tmp:
        folder=Path(tmp)
        exe=folder/("WindowProbe118"+secrets.token_hex(4)+".exe")
        (folder/"Probe.cs").write_text(CS,"utf8")
        refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
        refs+=[str(D/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
        for s in ("Core","WinForms"):
            path=O/"release"/("Microsoft.Web.WebView2."+s+".dll")
            copy=folder/path.name;shutil.copyfile(path,copy)
            refs.append(str(copy.with_suffix("")))
        files=[C/"Client.cs",C/"BrowserCommands.cs",C/"Remote113.cs",*[src/n for n in sources]]
        report["hashes"]={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
        cmd=[D/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe","/main:Synthetic118",
             "/out:"+str(exe),*["/r:"+s+".dll" for s in refs],*files,folder/"Probe.cs"]
        built=subprocess.run(cmd,cwd=folder,env=dict(os.environ,TEMP=tmp,TMP=tmp),timeout=45,capture_output=True)
        report["compiler"]=built.returncode
        if built.returncode:
            print(built.stdout.decode("utf8","replace").replace(str(C),"<project>")[-1100:]);return
        shutil.copyfile(exe,folder/"SyntheticWindow118.exe")
        probe(folder,exe)

if __name__=="__main__":
    start=time.monotonic()
    try:run()
    except Exception as e:
        report["error"]=type(e).__name__
        if isinstance(e,OSError):report["os_code"]=e.errno
    report["seconds"]=round(time.monotonic()-start,3)
    print(json.dumps({k:v for k,v in report.items() if k!="hashes"}))
    (O/"apps118.json").write_text(json.dumps(report,indent=2),"utf8")
    raise SystemExit(0 if report["ok"] else 1)
