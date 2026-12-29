"""Compile against the packaged WebView2 SDK, check endpoint validation only.
No GUI, service, network or registry writes."""
from pathlib import Path
import tempfile, os, subprocess, shutil

ROOT=Path(__file__).resolve().parent
RELEASE=ROOT/"out/win113/release"
if not (RELEASE/"Microsoft.Web.WebView2.Core.dll").is_file():RELEASE=ROOT/"out/win110/release"
SOURCES=ROOT/"out/win113/src"
if not (SOURCES/"ChatWindow.cs").is_file():SOURCES=ROOT/"out/win110/src"
HARNESS=r"""
using System;
internal sealed partial class ChatWindow {
    public static void ValidateRemote113(){
        if(RemoteOrigin113("https://remote.example.org/")!="https://remote.example.org")throw new Exception("origin");
        int n=0;
        foreach(var value in new[]{"","https://127.0.0.1","https://[::1]","https://localhost","https://remote.local","http://remote.example.org","https://name@remote.example.org","https://remote.example.org/session","https://remote.example.org/?abc","https://remote.example.org#xyz","https://remote.example.org:8443","file:///tmp/foo","javascript:void(0)"}){
            if(RemoteOrigin113(value)!="") throw new Exception("invalid endpoint accepted");
            n++;
        }
        Console.WriteLine("1 valid origin, "+n+" rejected, server: "+(AdminEndpoint113()==""?"not configured":"configured, not contacted"));
    }
}
class VerifyRemote { public static void Main(){ChatWindow.ValidateRemote113();} }
"""
with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)
    for dll in ("Microsoft.Web.WebView2.Core.dll","Microsoft.Web.WebView2.WinForms.dll"):
        shutil.copyfile(RELEASE/dll,tmp/dll)
    (tmp/"VerifyRemote.cs").write_text(HARNESS,encoding="utf-8")
    d=Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319"
    refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
    refs+=[str(d/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
    refs+=[str(tmp/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
    args=[d/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/main:VerifyRemote","/target:exe","/out:VerifyRemote.exe",*["/r:"+n+".dll" for n in refs],ROOT/"Client.cs",ROOT/"BrowserCommands.cs",ROOT/"Remote113.cs",*SOURCES.glob("*.cs"),"VerifyRemote.cs"]
    subprocess.run(args,cwd=tmp,check=True)
    subprocess.run([tmp/"VerifyRemote.exe"],cwd=tmp,check=True)
