"""Compile the native desktop client under a temporary entry point.
The entry point never starts Astra, WebView2, the backend or microphone.
No Form.Show, client profile or desktop capture.
"""
from pathlib import Path
import tempfile,subprocess,shutil
root=Path(__file__).resolve().parent
D=Path(r'C:/Windows/Microsoft.NET/Framework64/v4.0.30319')
stage=next(s for s in [root/'out/win1227/release',root/'out/win1226/release',root] if (s/'Microsoft.Web.WebView2.Core.dll').is_file())
sources=root/'out/win110/src'
cs="AstraDesk.cs ChatWindow.cs DesktopShot.cs Programs.cs VisualActions.cs WindowControl.cs".split()
refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
refs+=[str(D/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
probe=r"""
using System;
using System.Drawing;
internal sealed partial class HoloForm {
 [STAThread] public static void Main(){
  using(var actor=new HoloForm()){
   if(actor.Walk||actor.Visible||actor.started)throw new Exception("default");
   foreach(Rectangle area in new[]{new Rectangle(0,0,1280,720),new Rectangle(-1920,40,1920,1040),new Rectangle(12,0,240,400)}){
    var box=DockAt(area,actor.AvatarSize(area));
    if(!area.Contains(box)||box.Bottom!=area.Bottom||area.Right-box.Right>6)throw new Exception("dock position");
   }
   foreach(var stance in new[]{"patrol","hunt","talk","patrol","hunt","off"}){
    actor.Stance127(stance,true);
    if(actor.Walk!=(stance=="hunt")||actor.Visible||actor.started)throw new Exception("movement");
    if(stance=="hunt"&&actor.rest!=0)throw new Exception("delay");
    if(actor.mode!=(stance=="hunt"?"patrol":stance))throw new Exception("mode");
   }
  }
  Console.WriteLine("OK - native defaults, dock geometry x3, movement and mode x6. Hidden form only.");
 }
}
"""
with tempfile.TemporaryDirectory(dir=root) as tmp:
    folder=Path(tmp)
    (folder/"probe.cs").write_text(probe,"utf8")
    for x in ("Core","WinForms"):
        name="Microsoft.Web.WebView2."+x+".dll"
        shutil.copyfile(stage/name,folder/name)
        refs.append(str(folder/name)[:-4])
    subprocess.run([D/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:exe","/main:HoloForm",
                    "/out:"+str(folder/'wake127.exe'),*["/r:"+n+".dll" for n in refs],"Client.cs","BrowserCommands.cs","Remote113.cs","NativeButton125.cs",
                    *[sources/n for n in cs],folder/"probe.cs"],cwd=root,check=True)
    subprocess.run([folder/'wake127.exe'],cwd=folder,check=True,timeout=18)
