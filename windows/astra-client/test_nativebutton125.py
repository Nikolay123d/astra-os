"""Use the client host references but run only a synthetic policy entry point."""
import os
from pathlib import Path
import subprocess
import tempfile

C=Path(__file__).resolve().parent
D=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")
HARNESS=r'''
using System;
using System.Collections.Generic;
using Gate=ButtonPolicy125;
internal static class SyntheticButton125 {
    static int checks;
    static void Check(bool value,string label){
        if(!value)throw new Exception(label);
        checks++;
    }
    static void Reject(string expected,Action work) {
        try {work();}
        catch(Gate.Refusal e){Check(e.State==expected,"state "+e.State);return;}
        throw new Exception("allowed rejected action");
    }
    static Gate.Row Button(string name,string id){
        return new Gate.Row{Name=name,Id=id,Button=true,Enabled=true};
    }
    static void Main(){
        Check(Gate.Trusted("https://astra.local/index.html#home"),"local");
        foreach(string value in new[]{null,"https://other.invalid/",
            "https://astra.local.evil/index.html","https://astra.local/index.html/other",
            "https://astra.local/index.html?foo=1","https://astra.local/index.htmlfiles/frame.html"})
            Check(!Gate.Trusted(value),"foreign page");
        Check(Gate.Command("Нажми кнопку Пауза","ПАУЗА")=="пауза","label");
        Check(Gate.Command("Нажми кнопку Пуск","пуск")=="пуск","start");
        Check(Gate.Command("Натисни кнопку Знайти","Знайти")=="знайти","uk");
        Check(Gate.Command("Click button Play","play")=="play","en");
        foreach(string x in new[]{"Оплатить","Подтвердить","Разрешить","Send","Delete","Войти",
              "Регистрация","Купить","Ввести пароль","OK","Да","Продолжить","Удалить","Пауза и поиск","Пауза\n"})
            Reject("PERMISSION_REQUIRED",()=>Gate.Command("Нажми кнопку "+x,x));
        foreach(string x in new[]{"Найди кнопку Пауза","Скажи: нажми кнопку Пауза","Нажми кнопку Пуск","Нажми кнопку Пауза и затем Найти"})
            Reject("NEEDS_CLARIFICATION",()=>Gate.Command(x,"Пауза"));
        foreach(string x in new[]{"explorer","cmd","powershell","msedge","chrome","consent","SecHealthUI","mstsc","LogonUI"})
            Check(!Gate.SafeHost(x,"Example","ExampleWindow"),"process "+x);
        Check(!Gate.SafeHost("Example","Player","#32770"),"dialog");
        Check(!Gate.SafeHost("Other","Player","Chrome_WidgetWin_1"),"embedded web");
        Check(Gate.SafeHost("player","Player","Normal"),"ordinary");
        foreach(string title in new[]{"Оплата заказа","Вход","Вхід","Confirm payment","Підтвердження",
                                    "Введите пароль","CAPTCHA","Log in","Sign-in","API key"})
            Check(!Gate.SafeHost("Example",title,"Normal"),"title "+title);
        var target=Button("ПАУЗА","123");
        var other=Button("Пауза в очереди","888");
        var hidden=new Gate.Row{Name="Пауза",Button=false};
        var good=new[]{other,target,hidden};
        Check(Gate.Choose(good,"пауза")==target,"exact button only");
        Reject("NEEDS_CLARIFICATION",()=>Gate.Choose(new[]{target,Button("Пауза","456")},"пауза"));
        Reject("FAILED",()=>Gate.Choose(new[]{other},"пауза"));
        Reject("FAILED",()=>Gate.Choose(new[]{new Gate.Row{Name="Пауза",Id="x",Button=true}},"пауза"));
        foreach(var x in new[]{new Gate.Row{Password=true},new Gate.Row{Name="Введите пароль"},
                new Gate.Row{Name="Оплатить"},new Gate.Row{Name="Sign In"}})
            Reject("PERMISSION_REQUIRED",()=>Gate.Choose(new[]{target,x},"пауза"));
        Reject("PERMISSION_REQUIRED",()=>Gate.Choose(new[]{new Gate.Row{Name="Пауза",Button=true,Foreign=true,Id="x"}},"пауза"));
        int calls=0;
        Func<Gate.Row,Gate.Row,Action> prepare=(a,b)=>()=>{calls++;};
        foreach(int change in new[]{1,2,3,4}){
            int seen=0;
            Reject("FAILED",()=>Gate.Execute("пауза",()=>++seen!=change,()=>good,prepare,()=>true));
        }
        Reject("FAILED",()=>Gate.Execute("пауза",()=>true,()=>good,prepare,()=>false));
        Reject("FAILED",()=>Gate.Execute("пауза",()=>true,()=>good,(a,b)=>null,()=>true));
        int reads=0;
        Reject("FAILED",()=>Gate.Execute("пауза",()=>true,()=>++reads==1?good:new[]{Button("ПАУЗА","524")},prepare,()=>true));
        reads=0;
        Reject("NEEDS_CLARIFICATION",()=>Gate.Execute("пауза",()=>true,()=>++reads==1?good:new[]{target,target},prepare,()=>true));
        Check(calls==0,"all rejected");
        reads=0;
        Gate.Execute("пауза",()=>true,()=>{reads++;return good;},prepare,()=>true);
        Check(calls==1&&reads==2,"exactly one invocation");
        Console.WriteLine("NativeButton125 fixtures: "+checks+" checks. No Win32/UIA calls.");
    }
}
'''


def main():
    if C.drive.upper()!="C:":raise RuntimeError("Run on C:")
    with tempfile.TemporaryDirectory(dir=C) as tmp:
        sandbox=Path(tmp)
        harness=sandbox/"Tests.cs"
        harness.write_text(HARNESS,encoding="utf8")
        exe=sandbox/"Tests.exe"
        refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
        refs+=[str(D/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
        refs+=[str(C/"out/win110/release"/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
        files=[C/"out/win110/src"/(s+".cs") for s in ("AstraDesk","ChatWindow","DesktopShot","Programs","VisualActions","WindowControl")]
        files+=[C/(s+".cs") for s in ("Client","BrowserCommands","Remote113","NativeButton125")]
        env=dict(os.environ,TEMP=tmp,TMP=tmp)
        cmd=[D/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:exe",
             "/main:SyntheticButton125","/out:"+str(exe),*["/r:"+s+".dll" for s in refs],*files,harness]
        subprocess.run(cmd,cwd=sandbox,env=env,timeout=60,check=True)
        subprocess.run([exe],cwd=sandbox,env=env,timeout=10,check=True)

if __name__=="__main__":
    main()
